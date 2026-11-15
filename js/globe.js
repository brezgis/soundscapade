// The Earth as it is right now: NASA's Blue Marble by day, Black Marble city
// lights by night, with the terminator where the Sun really is at this moment.
// Drawn by a small WebGL shader into its own canvas, which the 2D scenes then
// paint like any other image. If WebGL isn't there, `ok` is false and the
// caller falls back to something simpler.

const rad = Math.PI / 180;

const VERT = `attribute vec2 p; varying vec2 v; void main(){ v = p; gl_Position = vec4(p, 0.0, 1.0); }`;

const FRAG = `
precision highp float;
varying vec2 v;
uniform sampler2D day, night, clouds;
uniform vec2 centre;      // lat, lon the globe is turned to (radians)
uniform vec3 sun;         // unit vector to the Sun, in Earth coordinates
uniform float room;       // how much wider than the planet the picture is
uniform float cloudShift; // clouds drift slowly round the planet
uniform float hasClouds;
uniform float lights;     // city lights gain

vec3 toEarth(vec3 n) {
  float sl = sin(centre.x), cl = cos(centre.x), so = sin(centre.y), co = cos(centre.y);
  float y = n.y * cl + n.z * sl, z = -n.y * sl + n.z * cl;
  return vec3(n.x * co + z * so, y, -n.x * so + z * co);
}

void main() {
  vec2 p = v * room;
  float r = length(p);
  // the Sun as seen from the camera, for lighting the air around the limb
  vec3 edge = toEarth(vec3(normalize(p), 0.0));
  float limbSun = smoothstep(-0.35, 0.5, dot(edge, sun));

  if (r > 1.0) {                                   // the glow of the atmosphere beyond the limb
    float h = r - 1.0;
    float a = exp(-h * 26.0) * 0.55 * (0.12 + 0.88 * limbSun) + exp(-h * 7.0) * 0.07 * (0.3 + 0.7 * limbSun);
    gl_FragColor = vec4(vec3(0.42, 0.66, 1.0) * a, a);
    return;
  }

  vec3 n = vec3(p, sqrt(1.0 - r * r));
  vec3 e = toEarth(n);
  vec2 uv = vec2(atan(e.x, e.z) / 6.2831853 + 0.5, 0.5 - asin(clamp(e.y, -1.0, 1.0)) / 3.14159265);
  float ndl = dot(e, sun);
  float lit = smoothstep(-0.1, 0.45, ndl);         // a soft terminator, as twilight is
  float dark = 1.0 - smoothstep(-0.22, 0.02, ndl);

  vec3 d = texture2D(day, uv).rgb;
  d = pow(d, vec3(0.92)) * 1.12;
  vec3 col = d * (0.035 + 1.05 * lit * (0.55 + 0.45 * max(ndl, 0.0)));
  // a little moonlight on the night side so the continents are still there
  col += d * vec3(0.07, 0.1, 0.17) * dark;

  vec3 nl = texture2D(night, uv).rgb;
  float city = max(0.0, max(nl.r, nl.g) - 0.06);
  col += vec3(1.0, 0.78, 0.48) * city * city * lights * dark;

  if (hasClouds > 0.5) {
    float c = texture2D(clouds, vec2(uv.x + cloudShift, uv.y)).r;
    c = smoothstep(0.18, 0.9, c);
    col = mix(col, vec3(1.0) * (0.03 + 0.97 * lit) + vec3(0.03, 0.04, 0.07) * dark, c * 0.8);
  }

  // sunset colour along the terminator, and the Sun's glint off the sea
  float band = exp(-pow((ndl - 0.03) / 0.07, 2.0));
  col += vec3(0.6, 0.26, 0.1) * band * 0.07;
  vec3 hv = normalize(toEarth(vec3(0.0, 0.0, 1.0)) + sun);
  float sea = step(d.r + d.g, d.b * 1.75);
  col += vec3(1.0, 0.93, 0.8) * pow(max(dot(e, hv), 0.0), 60.0) * 0.35 * sea * lit;

  // air: thicker toward the limb
  float f = pow(1.0 - n.z, 2.6);
  col = mix(col, vec3(0.45, 0.68, 1.0) * (0.1 + 0.9 * limbSun), f * 0.75);
  float a = smoothstep(1.0, 0.994, r);
  gl_FragColor = vec4(col * a, a) + vec4(vec3(0.42, 0.66, 1.0), 1.0) * (1.0 - a) * 0.55 * (0.12 + 0.88 * limbSun);
}`;

// Where the Sun is overhead right now, as a unit vector in Earth coordinates
// (good to about a degree: no equation of time).
export function sunVector(date = new Date()) {
  const start = Date.UTC(date.getUTCFullYear(), 0, 0);
  const dayOfYear = (date - start) / 864e5;
  const dec = 23.44 * rad * Math.sin((2 * Math.PI * (dayOfYear - 81)) / 365.24);
  const hours = date.getUTCHours() + date.getUTCMinutes() / 60 + date.getUTCSeconds() / 3600;
  const lon = (12 - hours) * 15 * rad;
  return [Math.cos(dec) * Math.sin(lon), Math.sin(dec), Math.cos(dec) * Math.cos(lon)];
}

// Unit view coordinates [x right, y up, z toward the eye] of a place, on a
// globe turned to face (lat0, lon0). Matches the shader.
export function project(lat, lon, lat0, lon0) {
  const p = lat * rad, l = (lon - lon0) * rad, P0 = lat0 * rad;
  return [
    Math.cos(p) * Math.sin(l),
    Math.cos(P0) * Math.sin(p) - Math.sin(P0) * Math.cos(p) * Math.cos(l),
    Math.sin(P0) * Math.sin(p) + Math.cos(P0) * Math.cos(p) * Math.cos(l),
  ];
}

export const ROOM = 1.22;   // the canvas is this much wider than the planet, for the air around it

export class Globe {
  // res: '2k' or '1k' textures; clouds only make sense on the big one
  constructor({ res = '2k', clouds = true } = {}) {
    this.canvas = document.createElement('canvas');
    this.ok = false;
    this.ready = false;
    const gl = (this.gl = this.canvas.getContext('webgl', { premultipliedAlpha: true, alpha: true, antialias: false }));
    if (!gl) return;
    const sh = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    try {
      const prog = (this.prog = gl.createProgram());
      gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT));
      gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
      gl.useProgram(prog);
    } catch (e) { console.warn('globe shader', e); return; }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    gl.enableVertexAttribArray(0);
    gl.bindAttribLocation(this.prog, 0, 'p');
    gl.linkProgram(this.prog); gl.useProgram(this.prog);
    gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
    this.u = Object.fromEntries(['day', 'night', 'clouds', 'centre', 'sun', 'room', 'cloudShift', 'hasClouds', 'lights']
      .map((n) => [n, gl.getUniformLocation(this.prog, n)]));
    this.ok = true;
    this.hasClouds = false;
    let pending = 2;
    const tex = (unit, src, then) => {
      const t = gl.createTexture(), img = new Image();
      img.onload = () => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, img);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        then();
      };
      img.onerror = () => { if (unit < 2) this.ok = false; };
      img.src = src;
    };
    const one = () => { if (--pending === 0) this.ready = true; };
    tex(0, `art/now/earth-day-${res}.jpg`, one);
    tex(1, `art/now/earth-night-${res}.jpg`, one);
    if (clouds) tex(2, 'art/now/earth-clouds-2k.jpg', () => { this.hasClouds = true; });
    this.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.ok = false; });
  }

  // Paint the globe turned to (lat, lon), `px` device pixels across (planet plus its air).
  render(lat, lon, px, t = 0, date = new Date()) {
    if (!this.ok || !this.ready) return false;
    const gl = this.gl, u = this.u;
    px = Math.max(16, Math.round(px));
    if (this.canvas.width !== px) { this.canvas.width = this.canvas.height = px; }
    gl.viewport(0, 0, px, px);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform1i(u.day, 0); gl.uniform1i(u.night, 1); gl.uniform1i(u.clouds, 2);
    gl.uniform2f(u.centre, lat * rad, lon * rad);
    gl.uniform3fv(u.sun, sunVector(date));
    gl.uniform1f(u.room, ROOM);
    gl.uniform1f(u.cloudShift, (t * 0.0006) % 1);
    gl.uniform1f(u.hasClouds, this.hasClouds ? 1 : 0);
    gl.uniform1f(u.lights, 2.6);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    return true;
  }
}
