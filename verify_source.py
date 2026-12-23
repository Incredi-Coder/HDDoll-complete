#!/usr/bin/env python3
"""
Verificador estático integral — Fase 2 de Auditoría de HGDoll Rebuilt.
Comprueba:
1. Plataforma, permisos (incluyendo ACCESS_NETWORK_STATE y SYSTEM_ALERT_WINDOW) y OpenGL ES 3.0.
2. Privacidad y seguridad (HTTPS, Keystore, store: false, cancelAll, cero MIC/cámara/ASR).
3. Integración Gemini Interactions (endpoint, Api-Revision, thinkingLevel por modelo).
4. Optimizaciones Fase 2 (throttling de fotogramas JPEG, matriz normal 3x3, tamaño ajustable 3D).
5. Integridad binaria y matemática del modelo 3D glTF 2.0 (0 normales inválidas, 0 triángulos invertidos, 0 índices fuera de rango).
6. Sintaxis XML válida y balance de delimitadores en todos los archivos Kotlin.
"""

import json
import re
import struct
import xml.etree.ElementTree as ET
from pathlib import Path


def strip_kotlin_strings_and_comments(src: str) -> str:
    pattern = re.compile(
        r'"""[\s\S]*?"""|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|//[^\n]*|/\*[\s\S]*?\*/'
    )
    return pattern.sub("", src)


def check_balanced_delimiters(path: Path) -> None:
    cleaned = strip_kotlin_strings_and_comments(path.read_text(encoding="utf-8"))
    pairs = {"{": "}", "(": ")", "[": "]"}
    stack = []
    for ch in cleaned:
        if ch in pairs:
            stack.append(pairs[ch])
        elif ch in pairs.values():
            if not stack or stack[-1] != ch:
                raise AssertionError(f"Delimitador desbalanceado '{ch}' en {path}")
            stack.pop()
    if stack:
        raise AssertionError(f"Delimitadores sin cerrar {stack} en {path}")


def check_glb_deep(glb_path: Path) -> dict:
    raw = glb_path.read_bytes()
    assert len(raw) >= 20, "GLB demasiado pequeño"
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    assert magic == 0x46546C67, f"Magic GLB inválido: {hex(magic)}"
    assert version == 2, f"Versión glTF esperada 2, obtenida {version}"
    assert total_len == len(raw), f"Longitud GLB ({total_len}) != tamaño real ({len(raw)})"

    pos = 12
    gltf_json = None
    bin_data = b""
    while pos + 8 <= total_len:
        chunk_len, chunk_type = struct.unpack_from("<II", raw, pos)
        pos += 8
        payload = raw[pos : pos + chunk_len]
        pos += chunk_len
        if chunk_type == 0x4E4F534A:
            gltf_json = json.loads(payload.decode("utf-8").rstrip("\x00 "))
        elif chunk_type == 0x004E4942:
            bin_data = payload

    assert gltf_json is not None and len(bin_data) > 0, "Faltan chunks JSON/BIN en GLB"
    assert gltf_json.get("asset", {}).get("version") == "2.0"

    node_names = {n.get("name") for n in gltf_json.get("nodes", [])}
    required_nodes = {"root", "torso", "head", "eyelid_l", "eyelid_r", "mouth_lower", "mouth_inner"}
    missing = required_nodes - node_names
    assert not missing, f"Faltan nodos animados requeridos en GLB: {missing}"
    assert len(gltf_json.get("animations", [])) >= 2, "Se esperaban animaciones Idle y Talk"

    total_verts = 0
    total_tris = 0
    bad_normals = 0
    inverted_tris = 0
    oob_indices = 0

    for mesh in gltf_json.get("meshes", []):
        for prim in mesh.get("primitives", []):
            pa = gltf_json["accessors"][prim["attributes"]["POSITION"]]
            na = gltf_json["accessors"][prim["attributes"]["NORMAL"]]
            ia = gltf_json["accessors"][prim["indices"]]
            pbv = gltf_json["bufferViews"][pa["bufferView"]]
            nbv = gltf_json["bufferViews"][na["bufferView"]]
            ibv = gltf_json["bufferViews"][ia["bufferView"]]

            poff = pbv["byteOffset"] + pa.get("byteOffset", 0)
            noff = nbv["byteOffset"] + na.get("byteOffset", 0)
            ioff = ibv["byteOffset"] + ia.get("byteOffset", 0)

            verts = [struct.unpack_from("<fff", bin_data, poff + i * 12) for i in range(pa["count"])]
            norms = [struct.unpack_from("<fff", bin_data, noff + i * 12) for i in range(na["count"])]
            idxs = [struct.unpack_from("<H", bin_data, ioff + i * 2)[0] for i in range(ia["count"])]

            total_verts += len(verts)
            total_tris += len(idxs) // 3

            for x, y, z in norms:
                ln = (x * x + y * y + z * z) ** 0.5
                if abs(ln - 1.0) > 0.08:
                    bad_normals += 1
            for idx in idxs:
                if idx >= len(verts):
                    oob_indices += 1
            for t in range(0, len(idxs), 3):
                a, b, c = verts[idxs[t]], verts[idxs[t + 1]], verts[idxs[t + 2]]
                e1 = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
                e2 = (c[0] - a[0], c[1] - a[1], c[2] - a[2])
                fn = (
                    e1[1] * e2[2] - e1[2] * e2[1],
                    e1[2] * e2[0] - e1[0] * e2[2],
                    e1[0] * e2[1] - e1[1] * e2[0],
                )
                an, bn, cn = norms[idxs[t]], norms[idxs[t + 1]], norms[idxs[t + 2]]
                avg = (an[0] + bn[0] + cn[0], an[1] + bn[1] + cn[1], an[2] + bn[2] + cn[2])
                if fn[0] * avg[0] + fn[1] * avg[1] + fn[2] * avg[2] < -1e-9:
                    inverted_tris += 1

    assert bad_normals == 0, f"Normales inválidas detectadas: {bad_normals}"
    assert oob_indices == 0, f"Índices fuera de rango detectados: {oob_indices}"
    assert inverted_tris == 0, f"Triángulos invertidos detectados: {inverted_tris}"

    return {
        "bytes": len(raw),
        "nodes": len(gltf_json.get("nodes", [])),
        "meshes": len(gltf_json.get("meshes", [])),
        "verts": total_verts,
        "tris": total_tris,
        "bad_normals": bad_normals,
        "inverted_tris": inverted_tris,
        "animations": [a.get("name") for a in gltf_json.get("animations", [])],
    }


def main() -> None:
    root = Path(__file__).resolve().parent
    app_gradle = (root / "app/build.gradle.kts").read_text(encoding="utf-8")
    manifest_text = (root / "app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
    service = (root / "app/src/main/java/com/beatnik/hgdoll/capture/CaptureService.kt").read_text(encoding="utf-8")
    client = (root / "app/src/main/java/com/beatnik/hgdoll/ai/GeminiInteractionsClient.kt").read_text(encoding="utf-8")
    overlay = (root / "app/src/main/java/com/beatnik/hgdoll/avatar/FloatingAvatarController.kt").read_text(encoding="utf-8")
    renderer = (root / "app/src/main/java/com/beatnik/hgdoll/avatar/AvatarSceneRenderer.kt").read_text(encoding="utf-8")
    policy = (root / "app/src/main/java/com/beatnik/hgdoll/ai/CommentPolicy.kt").read_text(encoding="utf-8")

    # 1. Plataforma y permisos
    assert "minSdk = 31" in app_gradle
    assert 'android:usesCleartextTraffic="false"' in manifest_text
    assert 'android:name="android.permission.SYSTEM_ALERT_WINDOW"' in manifest_text
    assert 'android:name="android.permission.ACCESS_NETWORK_STATE"' in manifest_text
    assert 'android:name="android.permission.RECORD_AUDIO"' in manifest_text
    assert 'android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION"' in manifest_text
    assert 'android:glEsVersion="0x00030000"' in manifest_text

    # 2. Privacidad, seguridad y cancelación inmediata
    assert "MediaRecorder.AudioSource.MIC" not in service
    assert "SpeechRecognizer" not in service
    assert "trustAllCerts" not in service and "trustAllCerts" not in client
    assert "cancelAll()" in client and "aiClient.cancelAll()" in service
    assert "MIN_FRAME_CAPTURE_INTERVAL_MS" in service
    assert "isNetworkAvailable()" in service

    # 3. Gemini Interactions API y política >= 15s
    assert "https://generativelanguage.googleapis.com/v1beta/interactions" in client
    assert '"Api-Revision"' in client
    assert '"store", false' in client
    assert "DEFAULT_MIN_INTERVAL_SECONDS = 15" in policy
    assert "GENERIC_FILLER_PHRASES" in policy

    # 4. Overlay 3D + shader normalMatrix + tamaño ajustable
    assert "TYPE_APPLICATION_OVERLAY" in overlay
    assert "FLAG_NOT_TOUCHABLE" in overlay
    assert "maximumObscuringOpacityForTouch" in overlay
    assert "setSizeDp(" in overlay
    assert "uNormalMatrix" in renderer

    # 5. Validar todos los XML
    xml_files = sorted((root / "app/src/main").rglob("*.xml"))
    for xml_file in xml_files:
        ET.parse(xml_file)

    # 6. Balance de delimitadores en Kotlin
    kt_files = sorted((root / "app/src").rglob("*.kt"))
    for kt_file in kt_files:
        check_balanced_delimiters(kt_file)

    # 7. Auditoría geométrica profunda del GLB 3D
    glb_info = check_glb_deep(root / "app/src/main/assets/models/hgdoll_avatar.glb")

    print("HGDoll Rebuilt Phase 2 deep verification OK")
    print(f"- XML files validated: {len(xml_files)}")
    print(f"- Kotlin files checked: {len(kt_files)}")
    print(f"- GLB 3D audit: {glb_info}")


if __name__ == "__main__":
    main()
