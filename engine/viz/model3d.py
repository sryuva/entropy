"""3D viewer for the building model Entropy INGESTS.

This is a viewer, not a generator. It renders the geometry already present in
an IFC so the compliance output can be seen in context. It does NOT author or
infer a model (that authoring layer is deliberately out of scope), and it does
NOT claim element-level compliance: our checks are whole-building, so the 3D
view is colour-coded by MEP discipline (architecture / mechanical / plumbing /
electrical / fire), never by pass/fail. Overclaiming here would violate the
same honesty rule the rest of the pipeline follows.

Geometry comes from IfcOpenShell tessellation (world coordinates). The output
is a single self-contained HTML file (three.js is vendored + inlined) that
opens offline with no external requests. It is a deliverable written to a
workdir; client geometry is never committed to the repo.
"""
from __future__ import annotations

import json
from pathlib import Path

_VENDOR = Path(__file__).resolve().parent / "vendor"

# IFC element type -> (discipline, hex colour). Prefixes matched by is_a().
_DISCIPLINE = {
    "mechanical": ("#4C86C6", (
        "IfcDuctSegment", "IfcDuctFitting", "IfcAirTerminal", "IfcAirTerminalBox",
        "IfcFan", "IfcCoil", "IfcChiller", "IfcBoiler", "IfcCompressor",
        "IfcUnitaryEquipment", "IfcAirToAirHeatRecovery", "IfcDamper",
        "IfcDuctSilencer", "IfcCooledBeam", "IfcEvaporator", "IfcCondenser")),
    "plumbing": ("#1E9E6E", (
        "IfcPipeSegment", "IfcPipeFitting", "IfcValve", "IfcPump", "IfcTank",
        "IfcSanitaryTerminal", "IfcWasteTerminal", "IfcStackTerminal",
        "IfcInterceptor", "IfcFlowMeter")),
    "fire": ("#C0564A", (
        "IfcFireSuppressionTerminal", "IfcSprinkler")),
    "electrical": ("#E0A72E", (
        "IfcCableCarrierSegment", "IfcCableCarrierFitting", "IfcCableSegment",
        "IfcCableFitting", "IfcJunctionBox", "IfcLightFixture", "IfcLamp",
        "IfcOutlet", "IfcSwitchingDevice", "IfcElectricAppliance",
        "IfcElectricDistributionBoard", "IfcDistributionBoard",
        "IfcElectricGenerator", "IfcElectricMotor", "IfcTransformer",
        "IfcProtectiveDevice", "IfcSolarDevice")),
    "architecture": ("#C9C6BE", (
        "IfcWall", "IfcWallStandardCase", "IfcSlab", "IfcRoof", "IfcColumn",
        "IfcBeam", "IfcWindow", "IfcDoor", "IfcStair", "IfcStairFlight",
        "IfcRailing", "IfcCovering", "IfcCurtainWall", "IfcPlate", "IfcMember",
        "IfcFooting", "IfcRamp")),
    "space": ("#3FA7A0", ("IfcSpace", "IfcSpatialZone")),
}
_OTHER = ("#8A8F90", "other")


def classify(ifc_type: str) -> tuple[str, str]:
    """Return (discipline, hex colour) for an IFC element type."""
    for discipline, (colour, types) in _DISCIPLINE.items():
        if ifc_type in types:
            return discipline, colour
    return _OTHER[1], _OTHER[0]


def extract_meshes(ifc_path: Path, max_elements: int = 20000) -> dict:
    """Tessellate an IFC into per-discipline meshes. Honest failure: if
    IfcOpenShell cannot mesh an element, it is skipped and counted, never
    faked."""
    import ifcopenshell
    import ifcopenshell.geom as geom

    f = ifcopenshell.open(str(ifc_path))
    settings = geom.settings()
    settings.set(settings.USE_WORLD_COORDS, True)

    meshes: list[dict] = []
    counts: dict[str, int] = {}
    skipped = 0
    for el in f.by_type("IfcProduct"):
        if not getattr(el, "Representation", None):
            continue
        if len(meshes) >= max_elements:
            break
        try:
            shape = geom.create_shape(settings, el)
        except Exception:
            skipped += 1
            continue
        g = shape.geometry
        verts = list(g.verts)
        faces = list(g.faces)
        if not verts or not faces:
            continue
        discipline, colour = classify(el.is_a())
        counts[discipline] = counts.get(discipline, 0) + 1
        meshes.append({
            "type": el.is_a(),
            "discipline": discipline,
            "color": colour,
            "verts": [round(v, 4) for v in verts],
            "faces": faces,
        })

    # Camera framing: fit to the meaningful building elements, not a giant site
    # plane / terrain proxy (which would shrink the building to a dot).
    focus = [m for m in meshes if m["discipline"] != "other"] or meshes

    def _bbox(ms: list[dict]) -> dict:
        xs = [m["verts"][i] for m in ms for i in range(0, len(m["verts"]), 3)]
        ys = [m["verts"][i] for m in ms for i in range(1, len(m["verts"]), 3)]
        zs = [m["verts"][i] for m in ms for i in range(2, len(m["verts"]), 3)]
        return {"min": [min(xs), min(ys), min(zs)] if xs else [0, 0, 0],
                "max": [max(xs), max(ys), max(zs)] if xs else [1, 1, 1]}

    return {"meshes": meshes, "counts": counts, "skipped": skipped,
            "bbox": _bbox(focus)}


def _vendor(name: str) -> str:
    return (_VENDOR / name).read_text()


_DISCIPLINE_LABEL = {
    "mechanical": "Mechanical / HVAC",
    "plumbing": "Plumbing",
    "fire": "Fire suppression",
    "electrical": "Electrical",
    "architecture": "Architecture / structure",
    "space": "Spaces",
    "other": "Other",
}


def render_viewer_html(scene: dict, *, title: str,
                       summary_lines: list[str] | None = None) -> str:
    """Self-contained interactive 3D viewer HTML. three.js is inlined."""
    counts = scene["counts"]
    has_mep = any(counts.get(d) for d in ("mechanical", "plumbing", "fire",
                                          "electrical"))
    legend_rows = "".join(
        f'<div class="row"><span class="sw" style="background:'
        f'{_DISCIPLINE[d][0] if d in _DISCIPLINE else _OTHER[0]}"></span>'
        f'<span>{_DISCIPLINE_LABEL.get(d, d)}</span>'
        f'<span class="ct">{counts[d]}</span></div>'
        for d in sorted(counts, key=lambda k: -counts[k]))

    mep_note = ("" if has_mep else
                '<p class="note">No mechanical/plumbing/electrical elements '
                'were found in this IFC — it is an architecture-only export. '
                'The MEP disciplines colour-code automatically when present.</p>')

    summary_html = ""
    if summary_lines:
        summary_html = ('<h3>Compliance</h3>'
                        + "".join(f'<p class="sum">{s}</p>' for s in summary_lines)
                        + '<p class="note">Whole-building results. The 3D view '
                        'is coloured by discipline, not by pass/fail — Entropy '
                        'does not claim element-level verdicts.</p>')

    scene_json = json.dumps({"meshes": scene["meshes"], "bbox": scene["bbox"]})

    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} — Entropy 3D</title>
<style>
:root{{--ink:#0D2E36;--panel:#0f2a31;--hair:#20424a;--mut:#9fb4b6;--faint:#6f8a8d}}
*{{margin:0;box-sizing:border-box}}
html,body{{height:100%}}
body{{font-family:Inter,-apple-system,"Segoe UI",sans-serif;background:#08171b;color:#eaf1f1;overflow:hidden}}
#c{{position:fixed;inset:0}}
#panel{{position:fixed;top:0;right:0;width:300px;max-height:100%;overflow:auto;
background:rgba(13,46,54,.92);border-left:1px solid var(--hair);padding:20px 18px}}
h1{{font-size:15px;font-weight:600;letter-spacing:-.2px;margin-bottom:2px}}
.sub{{font-size:11px;color:var(--faint);font-family:ui-monospace,Menlo,monospace;margin-bottom:16px}}
h3{{font-size:10.5px;letter-spacing:1.4px;color:var(--faint);text-transform:uppercase;
font-family:ui-monospace,Menlo,monospace;margin:18px 0 8px}}
.row{{display:flex;align-items:center;gap:8px;font-size:13px;padding:3px 0}}
.sw{{width:12px;height:12px;border-radius:3px;flex:none}}
.ct{{margin-left:auto;color:var(--mut);font-family:ui-monospace,Menlo,monospace;font-size:12px}}
.sum{{font-size:13px;color:#dfeaea;padding:2px 0}}
.note{{font-size:11px;color:var(--faint);line-height:1.5;margin-top:10px}}
#hint{{position:fixed;left:14px;bottom:12px;font-size:11px;color:var(--faint);
font-family:ui-monospace,Menlo,monospace}}
</style></head>
<body>
<canvas id="c"></canvas>
<div id="panel">
  <h1>{title}</h1>
  <div class="sub">ENTROPY · INGESTED MODEL VIEW</div>
  <h3>Disciplines</h3>
  {legend_rows}
  {mep_note}
  {summary_html}
</div>
<div id="hint">drag to orbit · scroll to zoom · right-drag to pan</div>
<script>{_vendor('three.min.js')}</script>
<script>{_vendor('OrbitControls.js')}</script>
<script>
const DATA = {scene_json};
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x08171b);
const bb = DATA.bbox, mn = bb.min, mx = bb.max;
const cx=(mn[0]+mx[0])/2, cy=(mn[1]+mx[1])/2, cz=(mn[2]+mx[2])/2;
const span = Math.max(mx[0]-mn[0], mx[1]-mn[1], mx[2]-mn[2], 1);
const cam = new THREE.PerspectiveCamera(50, window.innerWidth/window.innerHeight, span/1000, span*50);
cam.up.set(0,0,1);
cam.position.set(cx+span*1.4, cy-span*1.6, cz+span*1.1);
const renderer = new THREE.WebGLRenderer({{canvas:document.getElementById('c'),antialias:true}});
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setSize(window.innerWidth, window.innerHeight);
scene.add(new THREE.AmbientLight(0xffffff, 0.65));
const dir = new THREE.DirectionalLight(0xffffff, 0.7);
dir.position.set(cx+span, cy-span, cz+span*2); scene.add(dir);
const dir2 = new THREE.DirectionalLight(0xbcd, 0.3);
dir2.position.set(cx-span, cy+span, cz+span); scene.add(dir2);
for (const m of DATA.meshes) {{
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(m.verts, 3));
  geo.setIndex(m.faces);
  geo.computeVertexNormals();
  const isSpace = m.discipline === 'space';
  const mat = new THREE.MeshLambertMaterial({{
    color: new THREE.Color(m.color), transparent: isSpace, opacity: isSpace?0.12:1,
    side: THREE.DoubleSide }});
  scene.add(new THREE.Mesh(geo, mat));
}}
const grid = new THREE.GridHelper(span*3, 24, 0x20424a, 0x14313a);
grid.rotation.x = Math.PI/2; grid.position.set(cx, cy, mn[2]); scene.add(grid);
const controls = new THREE.OrbitControls(cam, renderer.domElement);
controls.target.set(cx, cy, cz); controls.update();
addEventListener('resize', () => {{
  cam.aspect = window.innerWidth/window.innerHeight; cam.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
}});
(function loop(){{ requestAnimationFrame(loop); controls.update(); renderer.render(scene, cam); }})();
</script>
</body></html>"""


def build_viewer(ifc_path: Path, out_html: Path, *, title: str | None = None,
                 summary_lines: list[str] | None = None) -> dict:
    scene = extract_meshes(ifc_path)
    html = render_viewer_html(
        scene, title=title or ifc_path.stem, summary_lines=summary_lines)
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html)
    return {"elements": len(scene["meshes"]), "skipped": scene["skipped"],
            "counts": scene["counts"], "out": str(out_html)}
