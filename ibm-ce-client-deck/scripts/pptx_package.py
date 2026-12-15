"""Package-level operations on .pptx files: pick, duplicate and reorder template slides.

Only depends on lxml. Works directly on the OPC zip so it does not rely on
python-pptx internals (which change between versions).

    from pptx_package import assemble
    assemble("templates/IBM_CE_Intro_presentation.pptx", [1, 5, 2, 2, 9], "out.pptx")

Each number is a 1-based slide index in the template. A number may repeat:
the first use keeps the original slide, later uses are copies. Template
slides that are not listed are removed, along with any media, notes and
other parts that nothing references any more.
"""
import posixpath
import re
import sys
import zipfile
from collections import OrderedDict, deque

from lxml import etree

NS = {
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "ct": "http://schemas.openxmlformats.org/package/2006/content-types",
    "ep": "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties",
}
RT_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
SLIDE_CT = "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"
PRES = "ppt/presentation.xml"
PRES_RELS = "ppt/_rels/presentation.xml.rels"
CT = "[Content_Types].xml"


def _q(prefix, tag):
    return "{%s}%s" % (NS[prefix], tag)


def rels_name(part):
    d, base = posixpath.split(part)
    return posixpath.join(d, "_rels", base + ".rels")


def resolve(part, target):
    if target.startswith("/"):
        return target[1:]
    return posixpath.normpath(posixpath.join(posixpath.dirname(part), target))


class Package:
    def __init__(self, path):
        self.files = OrderedDict()
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                self.files[info.filename] = z.read(info.filename)

    def xml(self, name):
        return etree.fromstring(self.files[name])

    def put(self, name, root):
        self.files[name] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def save(self, path):
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(CT, self.files[CT])
            for name, data in self.files.items():
                if name != CT:
                    z.writestr(name, data)

    # ------------------------------------------------------------------
    def slide_list(self):
        """[(sldId element, rId, part name)] in presentation order."""
        pres = self.xml(PRES)
        rels = {r.get("Id"): r for r in self.xml(PRES_RELS)}
        out = []
        for sid in pres.find(_q("p", "sldIdLst")):
            rid = sid.get(_q("r", "id"))
            out.append((sid.get("id"), rid, resolve(PRES, rels[rid].get("Target"))))
        return out

    def prune(self):
        """Delete parts that are no longer reachable through relationships."""
        reachable = set()
        queue = deque()
        for rel in self.xml("_rels/.rels"):
            if rel.get("TargetMode") != "External":
                queue.append(resolve("", rel.get("Target")))
        while queue:
            part = queue.popleft()
            if part in reachable or part not in self.files:
                continue
            reachable.add(part)
            rn = rels_name(part)
            if rn in self.files:
                for rel in self.xml(rn):
                    if rel.get("TargetMode") == "External":
                        continue
                    queue.append(resolve(part, rel.get("Target")))
        keep = {CT, "_rels/.rels"} | reachable | {rels_name(p) for p in reachable}
        removed = [n for n in self.files if n not in keep]
        for n in removed:
            del self.files[n]
        ct = self.xml(CT)
        for ov in list(ct.findall(_q("ct", "Override"))):
            if ov.get("PartName").lstrip("/") not in self.files:
                ct.remove(ov)
        self.put(CT, ct)
        return removed


def assemble(template, order, out_path):
    pkg = Package(template)
    src = pkg.slide_list()
    for n in order:
        if not 1 <= n <= len(src):
            raise ValueError(f"template slide {n} does not exist (template has {len(src)} slides)")

    pres = pkg.xml(PRES)
    prels = pkg.xml(PRES_RELS)
    ct = pkg.xml(CT)

    max_id = max(int(s[0]) for s in src)
    max_rid = max(int(re.sub(r"\D", "", r.get("Id")) or 0) for r in prels)
    max_num = max(int(m.group(1)) for n in pkg.files
                  for m in [re.match(r"ppt/slides/slide(\d+)\.xml$", n)] if m)

    used, entries = set(), []
    for n in order:
        sid, rid, part = src[n - 1]
        if n not in used:
            used.add(n)
            entries.append((sid, rid))
            continue
        max_num += 1
        new_part = f"ppt/slides/slide{max_num}.xml"
        pkg.files[new_part] = pkg.files[part]
        if rels_name(part) in pkg.files:
            rels = pkg.xml(rels_name(part))
            for rel in list(rels):
                if rel.get("Type", "").endswith("/notesSlide"):
                    rels.remove(rel)
            pkg.put(rels_name(new_part), rels)
        ov = etree.SubElement(ct, _q("ct", "Override"))
        ov.set("PartName", "/" + new_part)
        ov.set("ContentType", SLIDE_CT)
        max_rid += 1
        new_rid = f"rId{max_rid}"
        rel = etree.SubElement(prels, _q("rel", "Relationship"))
        rel.set("Id", new_rid)
        rel.set("Type", RT_SLIDE)
        rel.set("Target", f"slides/slide{max_num}.xml")
        max_id += 1
        entries.append((str(max_id), new_rid))

    lst = pres.find(_q("p", "sldIdLst"))
    for child in list(lst):
        lst.remove(child)
    for sid, rid in entries:
        el = etree.SubElement(lst, _q("p", "sldId"))
        el.set("id", sid)
        el.set(_q("r", "id"), rid)
    # sections would reference removed slide ids; drop them if present
    for sect in pres.iter("{http://schemas.microsoft.com/office/powerpoint/2010/main}sectionLst"):
        ext = sect.getparent()
        ext.getparent().remove(ext)

    unused_rids = {src[i][1] for i in range(len(src)) if (i + 1) not in used}
    for rel in list(prels):
        if rel.get("Id") in unused_rids:
            prels.remove(rel)

    pkg.put(PRES, pres)
    pkg.put(PRES_RELS, prels)
    pkg.put(CT, ct)
    pkg.prune()

    if "docProps/app.xml" in pkg.files:
        app = pkg.xml("docProps/app.xml")
        s = app.find(_q("ep", "Slides"))
        if s is not None:
            s.text = str(len(order))
        pkg.put("docProps/app.xml", app)
    pkg.save(out_path)
    return out_path


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("usage: pptx_package.py TEMPLATE.pptx OUT.pptx N [N ...]")
        sys.exit(2)
    assemble(sys.argv[1], [int(a) for a in sys.argv[3:]], sys.argv[2])
    print("wrote", sys.argv[2])
