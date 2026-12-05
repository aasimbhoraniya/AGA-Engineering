/* Self-contained WebGL2 Binary glTF 2.0 (.glb) Interactive 3D Product Viewer (v2 Future-Proof) */
(function () {
  "use strict";

  const BG_STORAGE_KEY = "aga_3d_bg_theme";
  const BG_THEMES = {
    studio: { cls: "bg-studio", label: "Studio" },
    white: { cls: "bg-white", label: "White" },
    grid: { cls: "bg-grid", label: "Eng Grid" },
    blueprint: { cls: "bg-blueprint", label: "Blueprint" },
    dark: { cls: "bg-dark", label: "Dark" },
  };

  function mat4Identity() {
    return new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  }

  function mat4Multiply(a, b) {
    const out = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        out[c * 4 + r] =
          a[0 * 4 + r] * b[c * 4 + 0] +
          a[1 * 4 + r] * b[c * 4 + 1] +
          a[2 * 4 + r] * b[c * 4 + 2] +
          a[3 * 4 + r] * b[c * 4 + 3];
      }
    }
    return out;
  }

  function mat3NormalFromMat4(m) {
    const a00 = m[0], a01 = m[1], a02 = m[2];
    const a10 = m[4], a11 = m[5], a12 = m[6];
    const a20 = m[8], a21 = m[9], a22 = m[10];
    const b01 = a22 * a11 - a12 * a21;
    const b11 = -a22 * a10 + a12 * a20;
    const b21 = a21 * a10 - a11 * a20;
    let det = a00 * b01 + a01 * b11 + a02 * b21;
    if (!det || Math.abs(det) < 1e-8) return new Float32Array([1, 0, 0, 0, 1, 0, 0, 0, 1]);
    det = 1.0 / det;
    // Transpose of inverse of upper-left 3x3 (column-major)
    return new Float32Array([
      b01 * det, b11 * det, b21 * det,
      (-a22 * a01 + a02 * a21) * det, (a22 * a00 - a02 * a20) * det, (-a21 * a00 + a01 * a20) * det,
      (a12 * a01 - a02 * a11) * det, (-a12 * a00 + a02 * a10) * det, (a11 * a00 - a01 * a10) * det,
    ]);
  }

  function mat4Perspective(fovy, aspect, near, far) {
    const f = 1.0 / Math.tan(fovy / 2);
    const nf = 1 / (near - far);
    return new Float32Array([
      f / aspect, 0, 0, 0,
      0, f, 0, 0,
      0, 0, (far + near) * nf, -1,
      0, 0, 2 * far * near * nf, 0,
    ]);
  }

  function mat4LookAt(eye, center, up) {
    let zx = eye[0] - center[0], zy = eye[1] - center[1], zz = eye[2] - center[2];
    let len = Math.hypot(zx, zy, zz) || 1;
    zx /= len; zy /= len; zz /= len;
    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    len = Math.hypot(xx, xy, xz) || 1;
    xx /= len; xy /= len; xz /= len;
    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;
    return new Float32Array([
      xx, yx, zx, 0,
      xy, yy, zy, 0,
      xz, yz, zz, 0,
      -(xx * eye[0] + xy * eye[1] + xz * eye[2]),
      -(yx * eye[0] + yy * eye[1] + yz * eye[2]),
      -(zx * eye[0] + zy * eye[1] + zz * eye[2]),
      1,
    ]);
  }

  function mat4FromTRS(t, q, s) {
    const x = q[0], y = q[1], z = q[2], w = q[3];
    const x2 = x + x, y2 = y + y, z2 = z + z;
    const xx = x * x2, xy = x * y2, xz = x * z2;
    const yy = y * y2, yz = y * z2, zz = z * z2;
    const wx = w * x2, wy = w * y2, wz = w * z2;
    const sx = s[0], sy = s[1], sz = s[2];
    return new Float32Array([
      (1 - (yy + zz)) * sx, (xy + wz) * sx, (xz - wy) * sx, 0,
      (xy - wz) * sy, (1 - (xx + zz)) * sy, (yz + wx) * sy, 0,
      (xz + wy) * sz, (yz - wx) * sz, (1 - (xx + yy)) * sz, 0,
      t[0], t[1], t[2], 1,
    ]);
  }

  function parseGLB(buffer) {
    if (!buffer || buffer.byteLength < 20) throw new Error("Empty or truncated GLB buffer");
    const view = new DataView(buffer);
    if (view.getUint32(0, true) !== 0x46546c67) throw new Error("Invalid GLB magic header");
    const version = view.getUint32(4, true);
    if (version !== 2) throw new Error("Unsupported glTF version: " + version);
    let offset = 12;
    let json = null;
    let bin = null;
    while (offset + 8 <= buffer.byteLength) {
      const chunkLen = view.getUint32(offset, true);
      const chunkType = view.getUint32(offset + 4, true);
      const chunkStart = offset + 8;
      if (chunkStart + chunkLen > buffer.byteLength) break;
      if (chunkType === 0x4e4f534a) {
        const text = new TextDecoder().decode(new Uint8Array(buffer, chunkStart, chunkLen));
        json = JSON.parse(text);
      } else if (chunkType === 0x004e4942) {
        bin = new Uint8Array(buffer, chunkStart, chunkLen);
      }
      offset = chunkStart + chunkLen;
    }
    if (!json || !bin) throw new Error("Missing JSON or BIN chunk in GLB");
    if (json.extensionsRequired && json.extensionsRequired.includes("KHR_draco_mesh_compression")) {
      throw new Error("Draco-compressed GLB requires decoder; falling back to gallery");
    }
    return { json, bin };
  }

  function readAccessor(json, bin, accessorIndex) {
    const acc = json.accessors[accessorIndex];
    if (!acc || typeof acc.bufferView !== "number") throw new Error("Unsupported sparse/empty accessor");
    const bv = json.bufferViews[acc.bufferView];
    const byteOffset = (bv.byteOffset || 0) + (acc.byteOffset || 0);
    const numComponents = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4, MAT4: 16 }[acc.type];
    const compSize = { 5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4 }[acc.componentType];
    if (!compSize) throw new Error("Unsupported accessor componentType: " + acc.componentType);

    const totalElems = acc.count * numComponents;
    const elemBytes = numComponents * compSize;
    const stride = bv.byteStride && bv.byteStride > elemBytes ? bv.byteStride : elemBytes;

    // Copy into an aligned buffer so TypedArray construction NEVER fails on odd offsets
    const packed = new Uint8Array(acc.count * elemBytes);
    if (stride === elemBytes) {
      packed.set(bin.subarray(byteOffset, byteOffset + acc.count * elemBytes));
    } else {
      for (let i = 0; i < acc.count; i++) {
        const src = byteOffset + i * stride;
        packed.set(bin.subarray(src, src + elemBytes), i * elemBytes);
      }
    }

    if (acc.componentType === 5126) return new Float32Array(packed.buffer);
    if (acc.componentType === 5123) return new Uint16Array(packed.buffer);
    if (acc.componentType === 5125) return new Uint32Array(packed.buffer);
    if (acc.componentType === 5121) return new Uint8Array(packed.buffer);
    if (acc.componentType === 5122) return new Int16Array(packed.buffer);
    return new Int8Array(packed.buffer);
  }

  function computeNormals(positions, indices) {
    const normals = new Float32Array(positions.length);
    const count = indices ? indices.length : positions.length / 3;
    for (let i = 0; i < count; i += 3) {
      const i0 = (indices ? indices[i] : i) * 3;
      const i1 = (indices ? indices[i + 1] : i + 1) * 3;
      const i2 = (indices ? indices[i + 2] : i + 2) * 3;
      const ax = positions[i1] - positions[i0], ay = positions[i1 + 1] - positions[i0 + 1], az = positions[i1 + 2] - positions[i0 + 2];
      const bx = positions[i2] - positions[i0], by = positions[i2 + 1] - positions[i0 + 1], bz = positions[i2 + 2] - positions[i0 + 2];
      const nx = ay * bz - az * by, ny = az * bx - ax * bz, nz = ax * by - ay * bx;
      normals[i0] += nx; normals[i0 + 1] += ny; normals[i0 + 2] += nz;
      normals[i1] += nx; normals[i1 + 1] += ny; normals[i1 + 2] += nz;
      normals[i2] += nx; normals[i2 + 1] += ny; normals[i2 + 2] += nz;
    }
    for (let i = 0; i < normals.length; i += 3) {
      const l = Math.hypot(normals[i], normals[i + 1], normals[i + 2]) || 1;
      normals[i] /= l; normals[i + 1] /= l; normals[i + 2] /= l;
    }
    return normals;
  }

  function buildDrawCalls(gl, json, bin) {
    const drawCalls = [];
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;
    let totalTriangles = 0;

    function visitNode(nodeIdx, parentMat) {
      const node = json.nodes[nodeIdx];
      if (!node) return;
      let local = mat4Identity();
      if (node.matrix) {
        local = new Float32Array(node.matrix);
      } else {
        local = mat4FromTRS(
          node.translation || [0, 0, 0],
          node.rotation || [0, 0, 0, 1],
          node.scale || [1, 1, 1]
        );
      }
      const world = mat4Multiply(parentMat, local);
      const normalMat = mat3NormalFromMat4(world);

      if (typeof node.mesh === "number" && json.meshes && json.meshes[node.mesh]) {
        const mesh = json.meshes[node.mesh];
        for (const prim of mesh.primitives) {
          if (!prim.attributes || typeof prim.attributes.POSITION !== "number") continue;
          const pos = readAccessor(json, bin, prim.attributes.POSITION);
          const idx = typeof prim.indices === "number" ? readAccessor(json, bin, prim.indices) : null;
          const norm = typeof prim.attributes.NORMAL === "number"
            ? readAccessor(json, bin, prim.attributes.NORMAL)
            : computeNormals(pos, idx);

          totalTriangles += Math.round((idx ? idx.length : pos.length / 3) / 3);

          for (let i = 0; i < pos.length; i += 3) {
            const x = pos[i], y = pos[i + 1], z = pos[i + 2];
            const wx = world[0] * x + world[4] * y + world[8] * z + world[12];
            const wy = world[1] * x + world[5] * y + world[9] * z + world[13];
            const wz = world[2] * x + world[6] * y + world[10] * z + world[14];
            if (wx < minX) minX = wx; if (wy < minY) minY = wy; if (wz < minZ) minZ = wz;
            if (wx > maxX) maxX = wx; if (wy > maxY) maxY = wy; if (wz > maxZ) maxZ = wz;
          }

          let baseColor = [0.74, 0.77, 0.80, 1.0];
          let metallic = 0.85;
          let roughness = 0.28;
          if (typeof prim.material === "number" && json.materials && json.materials[prim.material]) {
            const pbr = json.materials[prim.material].pbrMetallicRoughness || {};
            if (pbr.baseColorFactor) baseColor = pbr.baseColorFactor;
            if (typeof pbr.metallicFactor === "number") metallic = pbr.metallicFactor;
            if (typeof pbr.roughnessFactor === "number") roughness = pbr.roughnessFactor;
          }

          const vao = gl.createVertexArray();
          gl.bindVertexArray(vao);

          const posBuf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
          gl.bufferData(gl.ARRAY_BUFFER, pos, gl.STATIC_DRAW);
          gl.enableVertexAttribArray(0);
          gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);

          const normBuf = gl.createBuffer();
          gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
          gl.bufferData(gl.ARRAY_BUFFER, norm, gl.STATIC_DRAW);
          gl.enableVertexAttribArray(1);
          gl.vertexAttribPointer(1, 3, gl.FLOAT, false, 0, 0);

          let idxType = null;
          let idxBuf = null;
          let count = pos.length / 3;
          let lineBuf = null;
          let lineCount = 0;

          if (idx) {
            idxBuf = gl.createBuffer();
            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
            gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, idx, gl.STATIC_DRAW);
            idxType = idx instanceof Uint32Array ? gl.UNSIGNED_INT : (idx instanceof Uint8Array ? gl.UNSIGNED_BYTE : gl.UNSIGNED_SHORT);
            count = idx.length;

            const wire = new Uint32Array(idx.length * 2);
            for (let t = 0; t + 2 < idx.length; t += 3) {
              const a = idx[t], b = idx[t + 1], c = idx[t + 2];
              const o = t * 2;
              wire[o] = a; wire[o + 1] = b;
              wire[o + 2] = b; wire[o + 3] = c;
              wire[o + 4] = c; wire[o + 5] = a;
            }
            lineBuf = gl.createBuffer();
            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, lineBuf);
            gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, wire, gl.STATIC_DRAW);
            gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, idxBuf);
            lineCount = wire.length;
          }

          drawCalls.push({ vao, world, normalMat, baseColor, metallic, roughness, idxType, idxBuf, count, lineBuf, lineCount });
        }
      }

      if (node.children) {
        for (const ch of node.children) visitNode(ch, world);
      }
    }

    const sceneIdx = json.scene || 0;
    const scene = (json.scenes && json.scenes[sceneIdx]) || { nodes: (json.nodes || []).map((_, i) => i) };
    for (const rootIdx of scene.nodes || []) {
      visitNode(rootIdx, mat4Identity());
    }

    const cx = (minX + maxX) * 0.5;
    const cy = (minY + maxY) * 0.5;
    const cz = (minZ + maxZ) * 0.5;
    const radius = Math.max(0.25, Math.hypot(maxX - minX, maxY - minY, maxZ - minZ) * 0.5);
    return { drawCalls, center: [cx, cy, cz], radius, totalTriangles };
  }

  function createProgram(gl) {
    const vsSrc = `#version 300 es
      layout(location=0) in vec3 aPos;
      layout(location=1) in vec3 aNorm;
      uniform mat4 uMVP;
      uniform mat4 uModel;
      uniform mat3 uNormalMat;
      out vec3 vNorm;
      out vec3 vWorldPos;
      void main() {
        vec4 wp = uModel * vec4(aPos, 1.0);
        vWorldPos = wp.xyz;
        vNorm = uNormalMat * aNorm;
        gl_Position = uMVP * vec4(aPos, 1.0);
      }`;
    const fsSrc = `#version 300 es
      precision highp float;
      in vec3 vNorm;
      in vec3 vWorldPos;
      uniform vec3 uCamPos;
      uniform vec4 uColor;
      uniform float uMetallic;
      uniform float uRoughness;
      uniform float uWire;
      uniform float uWireDarkBg;
      out vec4 fragColor;
      void main() {
        if (uWire > 0.5) {
          fragColor = uWireDarkBg > 0.5 ? vec4(0.55, 0.82, 1.0, 0.92) : vec4(0.04, 0.16, 0.29, 0.9);
          return;
        }
        vec3 N = normalize(vNorm);
        vec3 V = normalize(uCamPos - vWorldPos);
        vec3 L1 = normalize(vec3(2.4, 3.2, 2.6));
        vec3 L2 = normalize(vec3(-2.6, 1.2, -1.8));
        vec3 L3 = normalize(vec3(0.0, -2.0, 2.0));

        float d1 = max(dot(N, L1), 0.0);
        float d2 = max(dot(N, L2), 0.0) * 0.45;
        float d3 = max(dot(N, L3), 0.0) * 0.28;

        vec3 H1 = normalize(L1 + V);
        vec3 H2 = normalize(L2 + V);
        float shininess = mix(96.0, 14.0, clamp(uRoughness, 0.05, 0.95));
        float spec1 = pow(max(dot(N, H1), 0.0), shininess) * mix(0.25, 1.15, uMetallic);
        float spec2 = pow(max(dot(N, H2), 0.0), shininess * 0.6) * 0.35;
        float fresnel = pow(1.0 - max(dot(N, V), 0.0), 3.0) * mix(0.12, 0.45, uMetallic);

        vec3 base = pow(uColor.rgb, vec3(1.0 / 2.2));
        vec3 lit = base * (0.36 + 0.72 * d1 + d2 + d3) + vec3(0.95, 0.97, 1.0) * (spec1 + spec2 + fresnel);
        fragColor = vec4(clamp(lit, 0.0, 1.0), 1.0);
      }`;
    function compile(type, src) {
      const sh = gl.createShader(type);
      gl.shaderSource(sh, src);
      gl.compileShader(sh);
      if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
      return sh;
    }
    const prog = gl.createProgram();
    gl.attachShader(prog, compile(gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    return prog;
  }

  window.initProduct3DViewer = function (container) {
    if (!container) return;
    const glbUrl = container.dataset.glbUrl;
    const productSlug = container.dataset.productSlug || "aga-model";
    const stage = container.querySelector("[data-viewer-stage]");
    const canvas = container.querySelector("[data-viewer-canvas]");
    const loadingEl = container.querySelector("[data-viewer-loading]");
    const progressEl = container.querySelector("[data-viewer-progress]");
    const statusTextEl = container.querySelector("[data-viewer-status]");
    const hintEl = container.querySelector("[data-viewer-hint]");
    const telemetryEl = container.querySelector("[data-viewer-telemetry]");
    const liveEl = container.querySelector("[data-viewer-live]");
    const galleryPanel = document.querySelector("[data-gallery-panel]");
    const viewerPanel = document.querySelector("[data-3d-panel]");
    const fallbackNotice = document.querySelector("[data-3d-fallback-notice]");

    function applyBackgroundTheme(themeKey) {
      const chosen = BG_THEMES[themeKey] ? themeKey : "studio";
      Object.values(BG_THEMES).forEach((t) => stage.classList.remove(t.cls));
      stage.classList.add(BG_THEMES[chosen].cls);
      container.querySelectorAll("[data-bg-choice]").forEach((b) => {
        const active = b.dataset.bgChoice === chosen;
        b.classList.toggle("active", active);
        b.setAttribute("aria-pressed", String(active));
      });
      try { localStorage.setItem(BG_STORAGE_KEY, chosen); } catch (_) {}
      return chosen;
    }

    let currentBg = "studio";
    try { currentBg = localStorage.getItem(BG_STORAGE_KEY) || "studio"; } catch (_) {}
    currentBg = applyBackgroundTheme(currentBg);

    container.querySelectorAll("[data-bg-choice]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        currentBg = applyBackgroundTheme(btn.dataset.bgChoice);
      });
    });

    function triggerFallback(reason) {
      if (liveEl) liveEl.textContent = "The 3D view could not load. Showing product photos instead.";
      if (fallbackNotice) {
        fallbackNotice.hidden = false;
        fallbackNotice.textContent = reason || "The 3D view couldn't load. Here are the product photos instead.";
      }
      if (viewerPanel) viewerPanel.hidden = true;
      if (galleryPanel) galleryPanel.hidden = false;
    }

    if (!glbUrl || !canvas) {
      triggerFallback("No interactive 3D model available for this product. Viewing product gallery.");
      return;
    }

    const gl = canvas.getContext("webgl2", { antialias: true, alpha: true, preserveDrawingBuffer: true });
    if (!gl) {
      triggerFallback("WebGL2 is unavailable on this browser. Showing product photos instead.");
      return;
    }

    canvas.addEventListener("webglcontextlost", function (e) {
      e.preventDefault();
      triggerFallback("3D graphics context was interrupted. Showing product photos instead.");
    });

    const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const DEFAULT_CAM = { yaw: 0.72, pitch: 0.42, distFactor: 2.75, panX: 0, panY: 0 };
    let state = {
      yaw: DEFAULT_CAM.yaw,
      pitch: DEFAULT_CAM.pitch,
      distFactor: DEFAULT_CAM.distFactor,
      panX: 0,
      panY: 0,
      target: null,
      autoRotate: false,
      wireframe: false,
      interacted: false,
      destroyed: false,
    };

    const controller = new AbortController();
    const timeoutId = setTimeout(function () {
      controller.abort();
      triggerFallback("3D model took too long to load. Here are the product photos instead.");
    }, 15000);

    async function fetchWithProgress(url) {
      const resp = await fetch(url, { signal: controller.signal });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const total = parseInt(resp.headers.get("content-length") || "0", 10);
      if (!resp.body || !total) {
        const buf = await resp.arrayBuffer();
        if (progressEl) progressEl.style.width = "100%";
        return buf;
      }
      const reader = resp.body.getReader();
      const chunks = [];
      let received = 0;
      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
        received += value.byteLength;
        const pct = Math.min(99, Math.round((received / total) * 100));
        if (progressEl) progressEl.style.width = pct + "%";
        if (statusTextEl) statusTextEl.textContent = "Loading 3D view... " + pct + "%";
      }
      const out = new Uint8Array(received);
      let pos = 0;
      for (const ch of chunks) { out.set(ch, pos); pos += ch.byteLength; }
      if (progressEl) progressEl.style.width = "100%";
      return out.buffer;
    }

    fetchWithProgress(glbUrl)
      .then(function (buf) {
        clearTimeout(timeoutId);
        const { json, bin } = parseGLB(buf);
        const prog = createProgram(gl);
        const sceneData = buildDrawCalls(gl, json, bin);
        if (!sceneData.drawCalls.length) throw new Error("Empty 3D mesh");

        if (telemetryEl) {
          telemetryEl.hidden = false;
          telemetryEl.textContent = Math.round(buf.byteLength / 1024) + " KB · " + sceneData.totalTriangles.toLocaleString() + " tris";
        }
        if (loadingEl) {
          loadingEl.classList.add("fade-out");
          setTimeout(function () { loadingEl.hidden = true; }, 260);
        }
        if (liveEl) liveEl.textContent = "Interactive 3D view loaded. Use drag, scroll, or arrow keys to inspect.";

        const uMVP = gl.getUniformLocation(prog, "uMVP");
        const uModel = gl.getUniformLocation(prog, "uModel");
        const uNormalMat = gl.getUniformLocation(prog, "uNormalMat");
        const uCamPos = gl.getUniformLocation(prog, "uCamPos");
        const uColor = gl.getUniformLocation(prog, "uColor");
        const uMetallic = gl.getUniformLocation(prog, "uMetallic");
        const uRoughness = gl.getUniformLocation(prog, "uRoughness");
        const uWire = gl.getUniformLocation(prog, "uWire");
        const uWireDarkBg = gl.getUniformLocation(prog, "uWireDarkBg");

        function hideHint() {
          if (!state.interacted) {
            state.interacted = true;
            if (hintEl) hintEl.style.opacity = "0";
            setTimeout(function () { if (hintEl) hintEl.hidden = true; }, 220);
          }
        }

        function animateToPreset(preset) {
          if (reducedMotion) {
            Object.assign(state, preset);
            state.target = null;
            return;
          }
          state.target = Object.assign({}, DEFAULT_CAM, preset);
        }

        function resizeCanvas() {
          const dpr = Math.min(window.devicePixelRatio || 1, 2);
          const rect = stage.getBoundingClientRect();
          const w = Math.max(200, Math.round(rect.width * dpr));
          const h = Math.max(200, Math.round(rect.height * dpr));
          if (canvas.width !== w || canvas.height !== h) {
            canvas.width = w;
            canvas.height = h;
          }
          gl.viewport(0, 0, canvas.width, canvas.height);
        }

        function renderFrame() {
          if (state.destroyed) return;
          resizeCanvas();

          if (state.target) {
            const k = 0.16;
            state.yaw += (state.target.yaw - state.yaw) * k;
            state.pitch += (state.target.pitch - state.pitch) * k;
            state.distFactor += (state.target.distFactor - state.distFactor) * k;
            state.panX += (state.target.panX - state.panX) * k;
            state.panY += (state.target.panY - state.panY) * k;
            if (
              Math.abs(state.target.yaw - state.yaw) < 0.004 &&
              Math.abs(state.target.pitch - state.pitch) < 0.004 &&
              Math.abs(state.target.distFactor - state.distFactor) < 0.005
            ) {
              Object.assign(state, state.target);
              state.target = null;
            }
          } else if (state.autoRotate && !reducedMotion) {
            state.yaw += 0.008;
          }

          gl.clearColor(0, 0, 0, 0);
          gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
          gl.enable(gl.DEPTH_TEST);

          const dist = sceneData.radius * state.distFactor;
          const cp = Math.cos(state.pitch);
          const center = [
            sceneData.center[0] + state.panX * sceneData.radius,
            sceneData.center[1] + state.panY * sceneData.radius,
            sceneData.center[2],
          ];
          const eye = [
            center[0] + dist * cp * Math.sin(state.yaw),
            center[1] + dist * Math.sin(state.pitch),
            center[2] + dist * cp * Math.cos(state.yaw),
          ];
          const aspect = canvas.width / Math.max(1, canvas.height);
          const proj = mat4Perspective(Math.PI / 4, aspect, sceneData.radius * 0.05, sceneData.radius * 40);
          const view = mat4LookAt(eye, center, [0, 1, 0]);
          const vp = mat4Multiply(proj, view);

          const darkBg = currentBg === "blueprint" || currentBg === "dark";
          gl.useProgram(prog);
          gl.uniform3fv(uCamPos, eye);
          gl.uniform1f(uWireDarkBg, darkBg ? 1.0 : 0.0);

          for (const dc of sceneData.drawCalls) {
            const mvp = mat4Multiply(vp, dc.world);
            gl.uniformMatrix4fv(uMVP, false, mvp);
            gl.uniformMatrix4fv(uModel, false, dc.world);
            gl.uniformMatrix3fv(uNormalMat, false, dc.normalMat);
            gl.uniform4fv(uColor, dc.baseColor);
            gl.uniform1f(uMetallic, dc.metallic);
            gl.uniform1f(uRoughness, dc.roughness);
            gl.uniform1f(uWire, state.wireframe ? 1.0 : 0.0);

            gl.bindVertexArray(dc.vao);
            if (state.wireframe && dc.lineBuf) {
              gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dc.lineBuf);
              gl.drawElements(gl.LINES, dc.lineCount, gl.UNSIGNED_INT, 0);
            } else if (dc.idxType && dc.idxBuf) {
              gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, dc.idxBuf);
              gl.drawElements(gl.TRIANGLES, dc.count, dc.idxType, 0);
            } else {
              gl.drawArrays(gl.TRIANGLES, 0, dc.count);
            }
          }
          requestAnimationFrame(renderFrame);
        }
        requestAnimationFrame(renderFrame);

        let dragging = false;
        let panMode = false;
        let lastX = 0, lastY = 0;
        let pinchDist = 0;

        canvas.addEventListener("contextmenu", function (e) { e.preventDefault(); });
        canvas.addEventListener("dblclick", function () { animateToPreset(DEFAULT_CAM); hideHint(); });
        canvas.addEventListener("pointerdown", function (e) {
          dragging = true;
          panMode = e.button === 2 || e.shiftKey;
          state.target = null;
          lastX = e.clientX;
          lastY = e.clientY;
          hideHint();
          canvas.setPointerCapture(e.pointerId);
        });
        canvas.addEventListener("pointermove", function (e) {
          if (!dragging) return;
          const dx = e.clientX - lastX;
          const dy = e.clientY - lastY;
          lastX = e.clientX;
          lastY = e.clientY;
          if (panMode) {
            state.panX = Math.max(-1.5, Math.min(1.5, state.panX - dx * 0.004));
            state.panY = Math.max(-1.5, Math.min(1.5, state.panY + dy * 0.004));
          } else {
            state.yaw -= dx * 0.01;
            state.pitch = Math.max(-1.35, Math.min(1.35, state.pitch + dy * 0.01));
          }
        });
        canvas.addEventListener("pointerup", function () { dragging = false; panMode = false; });
        canvas.addEventListener("pointercancel", function () { dragging = false; panMode = false; });

        canvas.addEventListener("touchstart", function (e) {
          if (e.touches.length === 2) {
            pinchDist = Math.hypot(
              e.touches[0].clientX - e.touches[1].clientX,
              e.touches[0].clientY - e.touches[1].clientY
            );
          }
        }, { passive: true });
        canvas.addEventListener("touchmove", function (e) {
          if (e.touches.length === 2) {
            const d = Math.hypot(
              e.touches[0].clientX - e.touches[1].clientX,
              e.touches[0].clientY - e.touches[1].clientY
            );
            if (pinchDist > 0) {
              const delta = (pinchDist - d) * 0.01;
              state.distFactor = Math.max(1.2, Math.min(6.0, state.distFactor + delta));
            }
            pinchDist = d;
            hideHint();
          }
        }, { passive: true });

        canvas.addEventListener("wheel", function (e) {
          if (document.activeElement === canvas || stage.classList.contains("is-fullscreen")) {
            e.preventDefault();
            state.target = null;
            state.distFactor = Math.max(1.2, Math.min(6.0, state.distFactor + (e.deltaY > 0 ? 0.22 : -0.22)));
            hideHint();
          }
        }, { passive: false });

        canvas.addEventListener("keydown", function (e) {
          state.target = null;
          if (e.key === "ArrowLeft") { state.yaw -= 0.14; e.preventDefault(); hideHint(); }
          else if (e.key === "ArrowRight") { state.yaw += 0.14; e.preventDefault(); hideHint(); }
          else if (e.key === "ArrowUp") { state.pitch = Math.min(1.35, state.pitch + 0.12); e.preventDefault(); hideHint(); }
          else if (e.key === "ArrowDown") { state.pitch = Math.max(-1.35, state.pitch - 0.12); e.preventDefault(); hideHint(); }
          else if (e.key === "+" || e.key === "=") { state.distFactor = Math.max(1.2, state.distFactor - 0.25); e.preventDefault(); }
          else if (e.key === "-") { state.distFactor = Math.min(6.0, state.distFactor + 0.25); e.preventDefault(); }
          else if (e.key.toLowerCase() === "r") { animateToPreset(DEFAULT_CAM); }
        });

        const btnReset = container.querySelector("[data-3d-reset]");
        const btnZoomIn = container.querySelector("[data-3d-zoom-in]");
        const btnZoomOut = container.querySelector("[data-3d-zoom-out]");
        const btnWire = container.querySelector("[data-3d-wireframe]");
        const btnAuto = container.querySelector("[data-3d-autorotate]");
        const btnFull = container.querySelector("[data-3d-fullscreen]");
        const btnSnap = container.querySelector("[data-3d-snapshot]");

        if (btnReset) btnReset.addEventListener("click", function () { animateToPreset(DEFAULT_CAM); hideHint(); });
        if (btnZoomIn) btnZoomIn.addEventListener("click", function () { state.distFactor = Math.max(1.2, state.distFactor - 0.35); hideHint(); });
        if (btnZoomOut) btnZoomOut.addEventListener("click", function () { state.distFactor = Math.min(6.0, state.distFactor + 0.35); hideHint(); });
        if (btnWire) btnWire.addEventListener("click", function () {
          state.wireframe = !state.wireframe;
          btnWire.setAttribute("aria-pressed", String(state.wireframe));
        });
        if (btnAuto) {
          if (reducedMotion) btnAuto.disabled = true;
          btnAuto.addEventListener("click", function () {
            if (reducedMotion) return;
            state.autoRotate = !state.autoRotate;
            btnAuto.setAttribute("aria-pressed", String(state.autoRotate));
          });
        }
        if (btnSnap) {
          btnSnap.addEventListener("click", function () {
            try {
              const link = document.createElement("a");
              link.download = productSlug + "-3d-view.png";
              link.href = canvas.toDataURL("image/png");
              link.click();
            } catch (_) {}
          });
        }
        if (btnFull) {
          btnFull.addEventListener("click", function () {
            const entering = !stage.classList.contains("is-fullscreen");
            stage.classList.toggle("is-fullscreen", entering);
            btnFull.textContent = entering ? "Exit Fullscreen" : "Fullscreen";
            btnFull.setAttribute("aria-pressed", String(entering));
          });
          document.addEventListener("keydown", function (e) {
            if (e.key === "Escape" && stage.classList.contains("is-fullscreen")) {
              stage.classList.remove("is-fullscreen");
              btnFull.textContent = "Fullscreen";
              btnFull.setAttribute("aria-pressed", "false");
              btnFull.focus();
            }
          });
        }

        // Camera Presets (Iso / Front / Top / Side)
        const PRESETS = {
          iso: { yaw: 0.72, pitch: 0.42, distFactor: 2.75, panX: 0, panY: 0 },
          front: { yaw: 0.0, pitch: 0.05, distFactor: 2.65, panX: 0, panY: 0 },
          top: { yaw: 0.0, pitch: 1.32, distFactor: 2.75, panX: 0, panY: 0 },
          side: { yaw: 1.57, pitch: 0.08, distFactor: 2.65, panX: 0, panY: 0 },
        };
        container.querySelectorAll("[data-3d-preset]").forEach(function (pbtn) {
          pbtn.addEventListener("click", function () {
            const preset = PRESETS[pbtn.dataset["3dPreset"]];
            if (preset) animateToPreset(preset);
            hideHint();
          });
        });
      })
      .catch(function (err) {
        clearTimeout(timeoutId);
        console.warn("3D viewer fallback:", err);
        triggerFallback("The 3D view couldn't load. Here are the product photos instead.");
      });
  };
})();
