#!/bin/bash
# Regenerates app/Summit.xcodeproj from app/project.yml. Use this instead of
# running `xcodegen generate` directly:
#
#   app/generate.sh
#
# Why a script:
# 1. OneDrive "bounces" a project folder that is deleted and recreated under the
#    same name (it becomes "Summit 2.xcodeproj"). XcodeGen always replaces the
#    folder, so we generate a twin (SummitGen.xcodeproj) next to it and copy its
#    files INTO the existing Summit.xcodeproj, file by file.
# 2. XcodeGen adds a plain folder reference to every local package. The Xcode app
#    then refuses to open Packages/SummitKit as a package ("already open as a
#    Folder") and reports "Missing package product 'SummitCore'". We delete that
#    folder reference; the XCLocalSwiftPackageReference stays, which is all Xcode
#    needs (the package shows under Package Dependencies).
set -euo pipefail
cd "$(dirname "$0")"
GEN=SummitGen
sed "s/^name: Summit\$/name: ${GEN}/" project.yml > ".${GEN}.yml"
trap 'rm -f ".${GEN}.yml"; rm -rf "${GEN}.xcodeproj"' EXIT
xcodegen generate -q --spec ".${GEN}.yml"
python3 - "$GEN" <<'EOF'
import os, re, shutil, sys
gen = sys.argv[1]
src = gen + ".xcodeproj"
dst = "Summit.xcodeproj"
pbx = open(os.path.join(src, "project.pbxproj"), encoding="utf-8").read()
# drop the folder reference to the local package and its entry in the Packages group
refs = re.findall(r"\t\t(\w+) /\* SummitKit \*/ = \{isa = PBXFileReference; lastKnownFileType = folder;[^\n]*\n", pbx)
for ref in refs:
    pbx = re.sub(r"\t\t" + ref + r" /\* SummitKit \*/ = \{isa = PBXFileReference;[^\n]*\n", "", pbx)
    pbx = re.sub(r"\t\t\t\t" + ref + r" /\* SummitKit \*/,\n", "", pbx)
# an empty Packages group is harmless but untidy: remove it if nothing is left in it
m = re.search(r"\t\t(\w+) /\* Packages \*/ = \{\n\t\t\tisa = PBXGroup;\n\t\t\tchildren = \(\n\t\t\t\);\n[^}]*\};\n", pbx)
if m:
    pbx = pbx.replace(m.group(0), "")
    pbx = re.sub(r"\t\t\t\t" + m.group(1) + r" /\* Packages \*/,\n", "", pbx)
pbx = pbx.replace(gen, "Summit")
assert "lastKnownFileType = folder; name = SummitKit" not in pbx
assert "XCLocalSwiftPackageReference" in pbx
os.makedirs(dst, exist_ok=True)
with open(os.path.join(dst, "project.pbxproj"), "w", encoding="utf-8") as f:
    f.write(pbx)
# shared schemes and workspace data, copied file by file into the existing folder
for root, _, files in os.walk(src):
    rel = os.path.relpath(root, src)
    for name in files:
        if rel == "." and name == "project.pbxproj":
            continue
        out_name = name.replace(gen, "Summit")
        out_dir = os.path.join(dst, rel)
        os.makedirs(out_dir, exist_ok=True)
        text = open(os.path.join(root, name), encoding="utf-8").read().replace(gen, "Summit")
        with open(os.path.join(out_dir, out_name), "w", encoding="utf-8") as f:
            f.write(text)
print("generated", dst, "(folder references to local packages removed:", len(refs), ")")
EOF
