// ÆTHERION — tiny raw-WebGL2 toolkit. No third-party code.

export function createContext(canvas) {
  const opts = {
    alpha: false,
    antialias: false,
    depth: false,
    stencil: false,
    premultipliedAlpha: false,
    preserveDrawingBuffer: false,
    powerPreference: 'high-performance',
    desynchronized: false,
  };
  const gl = canvas.getContext('webgl2', opts);
  if (!gl) return null;

  // HDR render targets when the driver exposes them, with a graceful RGBA8 path.
  let hdr = false;
  const cbf = gl.getExtension('EXT_color_buffer_float');
  const cbhf = gl.getExtension('EXT_color_buffer_half_float');
  if (cbf || cbhf) hdr = true;
  gl.getExtension('OES_texture_float_linear');
  gl.getExtension('WEBGL_lose_context');
  return { gl, hdr };
}

export function compileShader(gl, type, source, label = '') {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, source);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    const log = gl.getShaderInfoLog(sh) || 'unknown shader error';
    gl.deleteShader(sh);
    throw new Error(`[shader ${label}] ${log}`);
  }
  return sh;
}

export class Program {
  constructor(gl, vsSource, fsSource, label = 'program') {
    this.gl = gl;
    this.label = label;
    const vs = compileShader(gl, gl.VERTEX_SHADER, vsSource, label + '.vs');
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSource, label + '.fs');
    const p = gl.createProgram();
    gl.attachShader(p, vs);
    gl.attachShader(p, fs);
    gl.linkProgram(p);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) {
      const log = gl.getProgramInfoLog(p) || 'unknown link error';
      gl.deleteProgram(p);
      throw new Error(`[link ${label}] ${log}`);
    }
    this.program = p;
    this.loc = new Map();
    this.unit = 0;
  }

  use() {
    this.gl.useProgram(this.program);
    this.unit = 0;
    return this;
  }

  u(name) {
    if (!this.loc.has(name)) this.loc.set(name, this.gl.getUniformLocation(this.program, name));
    return this.loc.get(name);
  }

  f(name, v) { this.gl.uniform1f(this.u(name), v); return this; }
  i(name, v) { this.gl.uniform1i(this.u(name), v | 0); return this; }
  v2(name, x, y) { this.gl.uniform2f(this.u(name), x, y); return this; }
  v3(name, a, b, c) {
    const gl = this.gl;
    if (Array.isArray(a) || ArrayBuffer.isView(a)) gl.uniform3f(this.u(name), a[0], a[1], a[2]);
    else gl.uniform3f(this.u(name), a, b, c);
    return this;
  }
  v4(name, a, b, c, d) {
    const gl = this.gl;
    if (Array.isArray(a) || ArrayBuffer.isView(a)) gl.uniform4f(this.u(name), a[0], a[1], a[2], a[3]);
    else gl.uniform4f(this.u(name), a, b, c, d);
    return this;
  }
  m3(name, m) { this.gl.uniformMatrix3fv(this.u(name), false, m); return this; }
  m4(name, m) { this.gl.uniformMatrix4fv(this.u(name), false, m); return this; }
  tex(name, texture, target = null) {
    const gl = this.gl;
    gl.activeTexture(gl.TEXTURE0 + this.unit);
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.uniform1i(this.u(name), this.unit);
    this.unit++;
    return this;
  }
}

export class RenderTarget {
  constructor(gl, w, h, { hdr = false, depth = false, filter = null } = {}) {
    this.gl = gl;
    this.hdr = hdr;
    this.depth = depth;
    this.filter = filter || gl.LINEAR;
    this.texture = gl.createTexture();
    this.fbo = gl.createFramebuffer();
    this.rbo = null;
    this.w = 0;
    this.h = 0;
    this.resize(w, h);
  }

  resize(w, h) {
    this.gl.bindFramebuffer(this.gl.FRAMEBUFFER, null);
    w = Math.max(1, Math.floor(w));
    h = Math.max(1, Math.floor(h));
    if (w === this.w && h === this.h) return;
    this.w = w;
    this.h = h;
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    const internal = this.hdr ? gl.RGBA16F : gl.RGBA8;
    const type = this.hdr ? gl.HALF_FLOAT : gl.UNSIGNED_BYTE;
    gl.texImage2D(gl.TEXTURE_2D, 0, internal, w, h, 0, gl.RGBA, type, null);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, this.filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, this.filter);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

    gl.bindFramebuffer(gl.FRAMEBUFFER, this.fbo);
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, this.texture, 0);

    if (this.depth) {
      if (!this.rbo) {
        this.rbo = gl.createRenderbuffer();
        gl.bindRenderbuffer(gl.RENDERBUFFER, this.rbo);
        gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
        gl.framebufferRenderbuffer(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.RENDERBUFFER, this.rbo);
      } else {
        gl.bindRenderbuffer(gl.RENDERBUFFER, this.rbo);
        gl.renderbufferStorage(gl.RENDERBUFFER, gl.DEPTH_COMPONENT24, w, h);
      }
    }
    const status = gl.checkFramebufferStatus(gl.FRAMEBUFFER);
    if (status !== gl.FRAMEBUFFER_COMPLETE) {
      throw new Error(`Framebuffer incomplete: 0x${status.toString(16)}`);
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }

  bind() {
    this.gl.bindFramebuffer(this.gl.FRAMEBUFFER, this.fbo);
    this.gl.viewport(0, 0, this.w, this.h);
  }

  dispose() {
    const gl = this.gl;
    gl.deleteFramebuffer(this.fbo);
    gl.deleteTexture(this.texture);
    if (this.rbo) gl.deleteRenderbuffer(this.rbo);
  }
}

export function makeFullscreenVAO(gl) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0);
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  gl.bindVertexArray(null);
  return { vao, buf };
}

export function createMesh(gl, { positions, normals = null, uvs = null, indices = null }) {
  const vao = gl.createVertexArray();
  gl.bindVertexArray(vao);
  const buffers = [];

  const add = (data, loc, size) => {
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
    buffers.push({ buf, loc });
  };

  add(positions, 0, 3);
  if (normals) add(normals, 1, 3);
  if (uvs) add(uvs, 2, 2);

  let indexBuffer = null;
  let indexCount = 0;
  if (indices) {
    indexBuffer = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, indexBuffer);
    const big = positions.length / 3 > 65535;
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, big ? new Uint32Array(indices) : new Uint16Array(indices), gl.STATIC_DRAW);
    indexCount = indices.length;
  } else {
    indexCount = positions.length / 3;
  }

  gl.bindVertexArray(null);
  return {
    vao,
    buffers,
    indexBuffer,
    count: indexCount,
    indexed: !!indices,
    draw(mode = gl.TRIANGLES) {
      gl.bindVertexArray(vao);
      if (indexBuffer) gl.drawElements(mode, indexCount, positions.length / 3 > 65535 ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT, 0);
      else gl.drawArrays(mode, 0, indexCount);
    },
  };
}

export function addInstanceBuffer(gl, vaoState, loc, data, size) {
  gl.bindVertexArray(vaoState.vao);
  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
  gl.vertexAttribDivisor(loc, 1);
  gl.bindVertexArray(null);
  vaoState.buffers.push({ buf, loc });
  return buf;
}
