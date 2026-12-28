# Parte do icone minimo, que o Xcode aceita, e soma um pedaco do original por vez. Fica so o que passa.
# Uso no Mac: busca.py <app> <pasta do icone> <numero do Xcode, ex. 26.6>
import copy, glob, json, os, re, shutil, subprocess, sys, tempfile
app, tipo, quer = sys.argv[1:4]
src = f"icones/{app}/{tipo}/AppIcon.icon"; O = json.load(open(src + "/icon.json")); ios = open(f"icones/{app}/ios-minimo").read().strip()
out = f"saida/{app}-{tipo}-{quer}"; os.makedirs(out, exist_ok=True); T = tempfile.mkdtemp(); linhas = []
def diz(s): linhas.append(s); print(s, flush=True); open(out + "/RESUMO.md", "w").write("\n".join(linhas) + "\n")
X = {}
for p in glob.glob("/Applications/Xcode*.app"):
    if os.path.islink(p): continue
    v = subprocess.run(["xcodebuild", "-version"], capture_output=True, text=True, env={**os.environ, "DEVELOPER_DIR": p + "/Contents/Developer"}).stdout
    if v: X[v.split()[1]] = p
if quer not in X: diz(f"sem Xcode {quer}; tem {sorted(X)}"); sys.exit()
shutil.copytree(f"icones/{app}/Assets.xcassets", T + "/so-icone.xcassets"); shutil.rmtree(T + "/so-icone.xcassets/AppIcon.appiconset")
def grava(d, pasta):
    shutil.rmtree(pasta, ignore_errors=True); shutil.copytree(src, pasta); json.dump(d, open(pasta + "/icon.json", "w"), indent=2)
def compila(d, destino=None):
    i = T + "/AppIcon.icon"; grava(d, i); o = destino or T + "/o"; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    r = subprocess.run(["xcrun", "actool", "--compile", o, "--platform", "iphoneos", "--minimum-deployment-target", ios, "--target-device", "iphone", "--app-icon", "AppIcon",
        "--output-partial-info-plist", o + "/p.plist", "--output-format", "human-readable-text", i, T + "/so-icone.xcassets"], capture_output=True, text=True, env={**os.environ, "DEVELOPER_DIR": X[quer] + "/Contents/Developer"})
    t = r.stdout + r.stderr; ok = r.returncode == 0 and os.path.exists(o + "/Assets.car") and "error:" not in t and "Icon export exited" not in t
    if destino: open(o + "/registro.txt", "w").write(t)
    return ok, next((l for l in t.splitlines() if "couldn" in l or "Could not" in l or "error:" in l), "")[:160]
def padrao(k, g): # valor claro de um campo que muda por aparencia
    s = g.get(k + "-specializations"); return next((x["value"] for x in s if "appearance" not in x), None) if s else g.get(k)
C = {"fill": "automatic", "groups": [{"layers": [{"image-name": l["image-name"], "name": l["name"]} for l in g["layers"]], "shadow": {"kind": "neutral", "opacity": 0.5},
     "translucency": {"enabled": True, "value": 0.5}} for g in O["groups"]], "supported-platforms": {"squares": "shared"}}
ok, e = compila(C); diz(f"- base (todas as pecas, sem enfeite): {'PASSOU' if ok else 'recusado ' + e}")
def tenta(nome, *jeitos):
    global C
    for rot, f in jeitos:
        d = copy.deepcopy(C)
        if f(d) is False: continue
        ok, e = compila(d); diz(f"- {nome} [{rot}]: {'PASSOU' if ok else 'recusado: ' + e}")
        if ok: C = d; return True
    return False
def grupos(d): return zip(d["groups"], O["groups"])
def cada_grupo(*ks):
    def f(d):
        for a, b in grupos(d):
            for k in ks:
                if k in b: a[k] = b[k]
    return f
def fundo(d): d["fill"] = padrao("fill", O)
def vidro(d):
    for a, b in grupos(d):
        for x, y in zip(a["layers"], b["layers"]): x["glass"] = y.get("glass", True)
def sombra(d):
    for a, b in grupos(d): a["shadow"] = padrao("shadow", b)
def espaco(v): return lambda d: d.__setitem__("color-space-for-untagged-svg-colors", v)
def pecas(ap, conv=lambda v: v, base=False):
    def f(d):
        n = 0
        for a, b in grupos(d):
            for x, y in zip(a["layers"], b["layers"]):
                for s in y.get("fill-specializations", []):
                    if s.get("appearance") == ap:
                        L = x.setdefault("fill-specializations", [])
                        if base and not L: L.append({"value": "automatic"})
                        L.append({"appearance": ap, "value": conv(s["value"])}); n += 1
        return n > 0
    return f
def cinza(m):
    def c(v):
        g = v["solid"].split(":")[1].split(",")[0]; return {"solid": m.format(g=g)}
    return c
def fundo_esp(d): d.pop("fill", None); d["fill-specializations"] = O["fill-specializations"]
def sombra_esp(d):
    n = 0
    for a, b in grupos(d):
        if "shadow-specializations" in b: a.pop("shadow", None); a["shadow-specializations"] = b["shadow-specializations"]; n += 1
    return n > 0
def refr(d):
    if "features" not in O: return False
    d["features"] = O["features"]; cada_grupo("refractivity")(d)
tenta("cor do fundo", ("original", fundo)); tenta("vidro nas pecas", ("original", vidro)); tenta("nome dos grupos", ("original", cada_grupo("name")))
tenta("brilho (specular)", ("original", cada_grupo("specular"))); tenta("luz (lighting)", ("original", cada_grupo("lighting")))
tenta("translucidez", ("original", cada_grupo("translucency"))); tenta("sombra clara", ("original", sombra))
tenta("espaco de cor do SVG", ("srgb", espaco("srgb")), ("display-p3", espaco("display-p3")), ("extended-srgb", espaco("extended-srgb")))
tenta("pecas no escuro", ("original", pecas("dark")), ("com valor base", pecas("dark", base=True)))
tenta("pecas no tingido", ("original", pecas("tinted")), ("com valor base", pecas("tinted", base=True)), ("gray", pecas("tinted", cinza("gray:{g},1.00000"))), ("srgb", pecas("tinted", cinza("srgb:{g},{g},{g},1.00000"))))
tenta("fundo claro e escuro", ("original", fundo_esp)); tenta("sombra por aparencia", ("original", sombra_esp)); tenta("refracao", ("original", refr))
grava(C, out + "/AppIcon.icon"); ok, e = compila(C, out + "/final"); diz(f"- FINAL: {'PASSOU' if ok else 'recusado ' + e}")
t = next(iter(glob.glob(X[quer] + "/Contents/Applications/Icon Composer.app/Contents/Executables/ic*tool")), None); diz(f"- ferramenta de foto: {bool(t)}")
if t:
    open(out + "/ajuda.txt", "w").write(subprocess.run([t, "--help"], capture_output=True, text=True).stdout)
    for r in ("Default", "Dark", "TintedLight", "TintedDark", "ClearLight"):
        p = subprocess.run([t, out + "/AppIcon.icon", "--export-image", "--output-file", f"{out}/foto-{r}.png", "--platform", "iOS", "--rendition", r, "--width", "512", "--height", "512", "--scale", "1"], capture_output=True, text=True)
        if not os.path.exists(f"{out}/foto-{r}.png"): diz(f"  foto {r}: {(p.stdout + p.stderr)[:200]}")
