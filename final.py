# Icone corrigido: sem a linha do espaco de cor e com a cor exata de cada peca escrita em sRGB. Uso no Mac: final.py <Xcode, ex. 26.6>
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile
quer = sys.argv[1]; base = f"saida/xcode-{quer}"; os.makedirs(base, exist_ok=True); T = tempfile.mkdtemp(); linhas = []
def diz(s): linhas.append(s); print(s, flush=True); open(base + "/RESUMO.md", "w").write("\n".join(linhas) + "\n")
X = {}
for p in glob.glob("/Applications/Xcode*.app"):
    if os.path.islink(p): continue
    v = subprocess.run(["xcodebuild", "-version"], capture_output=True, text=True, env={**os.environ, "DEVELOPER_DIR": p + "/Contents/Developer"}).stdout
    if v: X[v.split()[1]] = p
if quer not in X: diz(f"sem Xcode {quer}; tem {sorted(X)}"); sys.exit()
def cor(svg):
    c = set(re.findall(r'fill="#([0-9A-Fa-f]{6})"', open(svg).read())); 
    if len(c) != 1 or "url(#" in open(svg).read(): return None # degrade: fica a cor do proprio desenho
    h = c.pop()
    return "srgb:" + ",".join(f"{int(h[i:i+2], 16) / 255:.5f}" for i in (0, 2, 4)) + ",1.00000"
def exato(d, src):
    for g in d["groups"]:
        for l in g["layers"]:
            s = [x for x in l.get("fill-specializations", []) if "appearance" in x]
            k = cor(f"{src}/Assets/{l['image-name']}")
            if k: l["fill-specializations"] = [{"value": {"solid": k}}] + s
for app in ("nodecam", "libreel", "cacador"):
    src = f"icones/{app}/vidro/AppIcon.icon"; O = json.load(open(src + "/icon.json")); ios = open(f"icones/{app}/ios-minimo").read().strip()
    cat = f"{T}/{app}.xcassets"; 
    if os.path.isdir(f"icones/{app}/Assets.xcassets"): shutil.copytree(f"icones/{app}/Assets.xcassets", cat); shutil.rmtree(cat + "/AppIcon.appiconset")
    else: os.makedirs(cat); open(cat + "/Contents.json", "w").write('{"info":{"author":"xcode","version":1}}')
    S = copy.deepcopy(O); S.pop("color-space-for-untagged-svg-colors", None); jeitos = {}
    if "features" in S:
        R = copy.deepcopy(S); exato(R, src); jeitos["com-refracao"] = R
        S.pop("features"); [g.pop("refractivity", None) for g in S["groups"]]
    E = copy.deepcopy(S); exato(E, src); jeitos["cor-exata"] = E
    for nome, d in jeitos.items():
        o = f"{base}/{app}/{nome}"; os.makedirs(o + "/pronto"); shutil.copytree(src, o + "/AppIcon.icon"); json.dump(d, open(o + "/AppIcon.icon/icon.json", "w"), indent=2)
        r = subprocess.run(["xcrun", "actool", "--compile", o + "/pronto", "--platform", "iphoneos", "--minimum-deployment-target", ios, "--target-device", "iphone", "--app-icon", "AppIcon",
            "--output-partial-info-plist", o + "/pronto/p.plist", "--output-format", "human-readable-text", o + "/AppIcon.icon", cat], capture_output=True, text=True, env={**os.environ, "DEVELOPER_DIR": X[quer] + "/Contents/Developer"})
        t = r.stdout + r.stderr; open(o + "/registro.txt", "w").write(t); ok = r.returncode == 0 and os.path.exists(o + "/pronto/Assets.car") and "error:" not in t and "Icon export exited" not in t
        diz(f"- {app}, {nome}, Xcode {quer}: {'PASSOU' if ok else 'recusado'}")
        if ok: open(o + "/conteudo.json", "w").write(subprocess.run(["xcrun", "assetutil", "--info", o + "/pronto/Assets.car"], capture_output=True, text=True).stdout)
        f = next(iter(glob.glob(X[quer] + "/Contents/Applications/Icon Composer.app/Contents/Executables/ic*tool")), None)
        for q in ("Default", "Dark") if f else (): subprocess.run([f, o + "/AppIcon.icon", "--export-image", "--output-file", f"{o}/foto-{q}.png", "--platform", "iOS", "--rendition", q, "--width", "1024", "--height", "1024", "--scale", "1"], capture_output=True)
