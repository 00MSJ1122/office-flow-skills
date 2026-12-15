import hashlib, json, re, sys
from pathlib import Path
import yaml
out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
failures=[]
metadata=[]
for folder in sorted((out/"skills").iterdir()):
    skill=(folder/"SKILL.md").read_text(encoding="utf-8")
    front=yaml.safe_load(skill.split("---",2)[1])
    if front["name"]!=folder.name: failures.append("Name mismatch: "+folder.name)
    ui=yaml.safe_load((folder/"agents/openai.yaml").read_text(encoding="utf-8"))
    short=ui["interface"]["short_description"]
    if not 25<=len(short)<=64: failures.append("UI length: "+folder.name)
    if "$"+folder.name not in ui["interface"]["default_prompt"]: failures.append("Prompt name: "+folder.name)
    if ui.get("policy",{}).get("allow_implicit_invocation") is False: failures.append("Unexpected explicit-only policy")
    metadata.append({"skill":folder.name,"short_description_chars":len(short)})
for file in out.rglob("*.md"):
    content=file.read_text(encoding="utf-8")
    for target in re.findall(r"\]\(([^)]+)\)",content):
        if "://" in target or target.startswith("#"): continue
        target=target.split("#",1)[0].strip("<>")
        if target and not (file.parent/target).exists(): failures.append(str(file.relative_to(out))+" -> "+target)
manifest=json.loads((out/"provenance/sources.json").read_text(encoding="utf-8"))
for source in manifest["sources"]:
    original=out/"provenance"/source["remix"]/"original-SKILL.md.txt"
    actual=hashlib.sha256(original.read_bytes()).hexdigest()
    if actual!=source["original_sha256"]: failures.append("Source hash mismatch: "+source["remix"])
    if source["stars"]>=50: failures.append("Star limit: "+source["remix"])
    skill_license=(out/"skills"/source["remix"]/"LICENSE").read_bytes()
    if skill_license!=(original.parent/"LICENSE").read_bytes(): failures.append("License mismatch: "+source["remix"])
result={"metadata":metadata,"relative_links":"checked", "source_hashes":"checked", "failures":failures}
print(json.dumps(result,ensure_ascii=False,indent=2))
raise SystemExit(bool(failures))
