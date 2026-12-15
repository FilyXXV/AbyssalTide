"""Illuminazione della scena 3D.

Il gioco usa un proprio shader GLSL (luce ambiente, direzionale, puntiforme e faretti, speculare, emissione e
nebbia esponenziale), così l'aspetto è lo stesso su ogni computer. Non si usa il generatore automatico di Panda3D
1.10 perché produce codice Cg, assente nelle versioni per Mac con chip Apple (i modelli apparivano neri), né
l'illuminazione classica di OpenGL, che sui Mac recenti è emulata in modo inaffidabile.

Lo shader è scritto in due varianti: GLSL 1.20 (contesti OpenGL 2.1, come quello predefinito su macOS) e
GLSL 1.50 (OpenGL 3.2 o superiore). Variabili d'ambiente per le prove:
    ABYSSAL_SHADING=glsl|auto|fixed   (auto = generatore di Panda3D, fixed = OpenGL classico)
    ABYSSAL_GLSL=120|150              (forza la variante dello shader)
"""

import os

from panda3d.core import NodePath, Shader, Vec4

MAX_LIGHTS = 8

_VERTEX_BODY = """
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat3 p3d_NormalMatrix;
IN vec4 p3d_Vertex;
IN vec3 p3d_Normal;
IN vec4 p3d_Color;
OUT vec3 v_pos;
OUT vec3 v_nrm;
OUT vec4 v_col;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    v_pos = (p3d_ModelViewMatrix * p3d_Vertex).xyz;
    v_nrm = p3d_NormalMatrix * p3d_Normal;
    v_col = p3d_Color;
}
"""

_FRAGMENT_BODY = """
uniform struct p3d_LightSourceParameters {
    vec4 diffuse;
    vec4 position;
    vec3 spotDirection;
    float spotCosCutoff;
    vec3 attenuation;
} p3d_LightSource[%(n)d];
uniform struct p3d_LightModelParameters {
    vec4 ambient;
} p3d_LightModel;
uniform struct p3d_MaterialParameters {
    vec4 emission;
    vec3 specular;
    float shininess;
} p3d_Material;
uniform vec4 p3d_ColorScale;
uniform float u_lit;
uniform vec4 u_fog;
IN vec3 v_pos;
IN vec3 v_nrm;
IN vec4 v_col;
FRAG_DECL

void main() {
    vec4 base = v_col * p3d_ColorScale;
    vec3 color = base.rgb;
    vec3 eye = normalize(-v_pos);
    if (u_lit > 0.5) {
        vec3 n = v_nrm;
        float len = length(n);
        n = len > 0.0001 ? n / len : eye;
        if (dot(n, eye) < 0.0) n = -n;              // facce visibili da entrambi i lati
        vec3 lit = p3d_LightModel.ambient.rgb * base.rgb;
        for (int i = 0; i < %(n)d; ++i) {
            vec3 lc = p3d_LightSource[i].diffuse.rgb;
            if (dot(lc, lc) < 0.000001) continue;
            vec4 lp = p3d_LightSource[i].position;
            vec3 l;
            float att = 1.0;
            if (lp.w == 0.0) {
                l = normalize(lp.xyz);
            } else {
                vec3 d = lp.xyz - v_pos;
                float dist = length(d);
                l = d / max(dist, 0.0001);
                vec3 a = p3d_LightSource[i].attenuation;
                att = 1.0 / max(a.x + a.y * dist + a.z * dist * dist, 0.0001);
                float cut = p3d_LightSource[i].spotCosCutoff;
                if (cut > -0.99) {
                    float c = dot(-l, normalize(p3d_LightSource[i].spotDirection));
                    att *= smoothstep(cut, cut + (1.0 - cut) * 0.35, c);
                }
            }
            float diff = max(dot(n, l), 0.0);
            lit += base.rgb * lc * diff * att;
            if (p3d_Material.shininess > 0.0 && diff > 0.0) {
                vec3 h = normalize(l + eye);
                lit += p3d_Material.specular * lc * pow(max(dot(n, h), 0.0), p3d_Material.shininess) * att;
            }
        }
        color = lit + p3d_Material.emission.rgb;
    }
    if (u_fog.w > 0.0) {
        float f = u_fog.w * length(v_pos);
        color = mix(u_fog.rgb, color, clamp(exp(-f * f), 0.0, 1.0));
    }
    FRAG_OUT = vec4(color, base.a);
}
"""

_mode = 'glsl'
_shader: Shader | None = None
_glsl_version = 0
_lit_roots: list[NodePath] = []


def _sources(version):
    fragment = _FRAGMENT_BODY % {'n': MAX_LIGHTS}
    if version >= 150:
        vs = '#version 150\n#define IN in\n#define OUT out\n' + _VERTEX_BODY
        fs = ('#version 150\n#define IN in\n' + fragment.replace('FRAG_DECL', 'out vec4 o_color;')
              .replace('FRAG_OUT', 'o_color'))
    else:
        vs = '#version 120\n#define IN attribute\n#define OUT varying\n' + _VERTEX_BODY
        fs = ('#version 120\n#define IN varying\n' + fragment.replace('FRAG_DECL', '')
              .replace('FRAG_OUT', 'gl_FragColor'))
    return vs, fs


def configure_shading(gsg):
    """Sceglie la modalità d'illuminazione in base alla scheda grafica; restituisce una descrizione."""
    global _mode, _shader, _glsl_version
    requested = os.environ.get('ABYSSAL_SHADING', 'glsl').strip().lower()
    _mode = requested if requested in ('glsl', 'auto', 'fixed') else 'glsl'
    try:
        major, minor = gsg.getDriverShaderVersionMajor(), gsg.getDriverShaderVersionMinor()
        driver = major * 100 + minor
        cg = bool(gsg.getSupportsCgProfile('glslv'))
    except Exception:  # pragma: no cover - driver insoliti
        driver, cg = 120, False
    if _mode == 'auto' and not cg:
        _mode = 'glsl'
    if _mode == 'glsl':
        forced = os.environ.get('ABYSSAL_GLSL', '').strip()
        _glsl_version = int(forced) if forced in ('120', '150') else (150 if driver >= 150 else 120)
        vs, fs = _sources(_glsl_version)
        _shader = Shader.make(Shader.SL_GLSL, vs, fs)
    return f'{_mode}' + (f' (GLSL {_glsl_version})' if _mode == 'glsl' else '')


def auto_shader_enabled():
    """True solo con il generatore automatico di Panda3D (punti in prospettiva gestiti dallo shader)."""
    return _mode == 'auto'


def enable_lighting(np):
    """Attiva l'illuminazione per un sottoalbero della scena."""
    if _mode == 'glsl' and _shader is not None:
        _lit_roots.append(np)
        np.setShader(_shader)
        np.setShaderInput('u_lit', 1.0)
        np.setShaderInput('u_fog', Vec4(0, 0, 0, 0))
    elif _mode == 'auto':
        np.setShaderAuto()


def set_lit(np):
    np.setShaderInput('u_lit', 1.0)


def set_unlit(np):
    """Colore pieno, senza luci (ologrammi, raggi, punti, cielo)."""
    np.setLightOff(1)
    np.setShaderInput('u_lit', 0.0)


def fog_off(np):
    np.setFogOff(1)
    np.setShaderInput('u_fog', Vec4(0, 0, 0, 0))


def set_fog(np, rgb, density):
    """Nebbia esponenziale al quadrato per lo shader GLSL (la Fog di Panda resta per le altre modalità)."""
    np.setShaderInput('u_fog', Vec4(rgb[0], rgb[1], rgb[2], density))


def verify_shader():
    """Da chiamare dopo i primi fotogrammi: se lo shader non si è compilato, torna all'OpenGL classico."""
    global _mode
    if _mode != 'glsl' or _shader is None or not _shader.getErrorFlag():
        return True
    _mode = 'fixed'
    for np in _lit_roots:
        np.clearShader()
    print('[Abyssal Tide] lo shader GLSL non è supportato da questa scheda grafica: uso l\'illuminazione classica')
    return False
