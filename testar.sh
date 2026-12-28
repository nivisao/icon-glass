#!/bin/bash
# Roda num Mac. Testa cada icone de vidro em cada Xcode instalado e guarda o que passar em saida/.
cd "$(dirname "$0")" || exit 1
QUAIS="${1:-nodefilm vhs}" # sem nada: testa os dois
mkdir -p saida; R=saida/RESUMO.md
echo "# Icone de vidro: $(sw_vers -productVersion)" > "$R"
testa() { # $1 xcode, $2 app, $3 nome do teste, $4 icone, $5 catalogo
  local o="saida/$2/$3/xcode-$1" m; m=$(cat "icones/$2/ios-minimo"); mkdir -p "$o"
  xcrun actool --compile "$o" --platform iphoneos --minimum-deployment-target "$m" --target-device iphone \
    --app-icon AppIcon --output-partial-info-plist "$o/p.plist" --output-format human-readable-text \
    "$4" "$5" > "$o/registro.txt" 2>&1
  local s=$?
  if [ $s -eq 0 ] && [ -f "$o/Assets.car" ] && ! grep -q "error:" "$o/registro.txt"; then
    xcrun assetutil --info "$o/Assets.car" > "$o/conteudo.json" 2>/dev/null
    echo "- PASSOU: $2, $3, Xcode $1 (partes de vidro: $(grep -cE 'IconGroup|IconImageStack' "$o/conteudo.json"))" >> "$R"
  else
    rm -f "$o/Assets.car"; echo "- recusado: $2, $3, Xcode $1: $(grep -m1 -E 'error:|exception' "$o/registro.txt" | cut -c1-180)" >> "$R"
  fi
}
foto() { # desenha o icone com a ferramenta do proprio Xcode, so para a gente ver; se falhar, segue
  local t o="saida/fotos/$3-$4-xcode-$2"; t=$(find "$1/Contents" -type f \( -name ictool -o -name icontool \) 2>/dev/null | head -1)
  [ -n "$t" ] || return 0; mkdir -p saida/fotos
  for r in Default Dark; do "$t" "icones/$3/$4/AppIcon.icon" --export-image --output-file "$o-$r.png" --platform iOS --rendition $r --width 512 --height 512 --scale 1 >> "$o.txt" 2>&1; done
  [ -f "$o-Default.png" ] || "$t" "icones/$3/$4/AppIcon.icon" --export-preview iOS Light 512 512 1 "$o-Default.png" >> "$o.txt" 2>&1
  return 0
}
T=$(mktemp -d)
for a in nodefilm vhs; do cp -R "icones/$a/Assets.xcassets" "$T/$a.xcassets"; rm -rf "$T/$a.xcassets/AppIcon.appiconset"; done
# icone minimo: se nem ele passar, o problema e o Xcode, nao o nosso arquivo
mkdir -p "$T/min/AppIcon.icon/Assets"; cp icones/vhs/vidro/AppIcon.icon/Assets/janela.svg "$T/min/AppIcon.icon/Assets/"
echo '{"fill":"automatic","groups":[{"layers":[{"image-name":"janela.svg","name":"janela"}],"shadow":{"kind":"neutral","opacity":0.5},"translucency":{"enabled":true,"value":0.5}}],"supported-platforms":{"squares":"shared"}}' > "$T/min/AppIcon.icon/icon.json"
find /Applications -maxdepth 1 -type d -name "Xcode*.app" | sort > "$T/xcodes"
while read -r X; do
  export DEVELOPER_DIR="$X/Contents/Developer"; v=$(xcodebuild -version 2>/dev/null | head -1 | sed 's/Xcode //'); [ -n "$v" ] || continue
  case "$QUAIS" in *vhs*) testa "$v" vhs minimo "$T/min/AppIcon.icon" "$T/vhs.xcassets";; esac
  for a in $QUAIS; do for d in vidro sem-refracao; do
    [ -d "icones/$a/$d" ] || continue
    testa "$v" "$a" "$d" "icones/$a/$d/AppIcon.icon" "$T/$a.xcassets"
    testa "$v" "$a" "$d-com-png" "icones/$a/$d/AppIcon.icon" "icones/$a/Assets.xcassets"
    foto "$X" "$v" "$a" "$d"
  done; done
done < "$T/xcodes"
cat "$R"; [ -n "$GITHUB_STEP_SUMMARY" ] && cat "$R" >> "$GITHUB_STEP_SUMMARY"
exit 0
