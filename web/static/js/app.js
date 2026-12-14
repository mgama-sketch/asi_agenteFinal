/* ==========================================================================
   Agente ASI · interfaz web (JavaScript vanilla)
   Chat-first: conversación, contexto del estudiante y modales de consulta.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (sel, raiz = document) => raiz.querySelector(sel);
  const $$ = (sel, raiz = document) => Array.from(raiz.querySelectorAll(sel));

  const esc = (valor) =>
    String(valor ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[c]));

  const estado = {
    perfiles: [],
    perfilId: null,
    enviando: false,
    turnoEvaluacion: 0,
    reglasCargadas: false,
    corpusCargado: false,
  };

  const MOVIL = window.matchMedia("(max-width: 1024px)");
  const cajaMensajes = $("#mensajes");

  /* ------------------------------------------------------------------ */
  /* Utilidades                                                          */
  /* ------------------------------------------------------------------ */
  async function api(ruta, opciones = {}) {
    const respuesta = await fetch(ruta, {
      headers: { "Content-Type": "application/json" },
      ...opciones,
    });
    let datos = null;
    try { datos = await respuesta.json(); } catch { datos = null; }
    if (!respuesta.ok) {
      const detalle = datos && datos.detail
        ? (typeof datos.detail === "string" ? datos.detail : JSON.stringify(datos.detail))
        : `Error HTTP ${respuesta.status}`;
      throw new Error(detalle);
    }
    return datos;
  }

  const numero = (valor) => new Intl.NumberFormat("es-CO").format(valor ?? 0);
  const hora = () => new Date().toLocaleTimeString("es-CO", { hour: "2-digit", minute: "2-digit" });

  function formatearValor(valor) {
    if (valor === null || valor === undefined) return '<span class="nd">sin dato</span>';
    if (valor === true) return "sí";
    if (valor === false) return "no";
    if (typeof valor === "object") return esc(JSON.stringify(valor));
    return esc(valor);
  }

  /* ------------------------------------------------------------------ */
  /* Markdown mínimo y seguro                                            */
  /* ------------------------------------------------------------------ */
  function inline(texto) {
    return texto
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
      .replace(/\[(F\d+|R\d+|Paso \d+)\]/g, '<span class="cite">$1</span>')
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  }

  function markdown(texto) {
    const lineas = esc(texto).split(/\r?\n/);
    const salida = [];
    let lista = null;
    let parrafo = [];

    const cerrar = () => {
      if (lista) { salida.push(`</${lista}>`); lista = null; }
      if (parrafo.length) { salida.push(`<p>${parrafo.join("<br>")}</p>`); parrafo = []; }
    };

    for (const linea of lineas) {
      const t = linea.trim();
      if (!t) { cerrar(); continue; }
      if (/^-{3,}$/.test(t)) { cerrar(); salida.push("<hr>"); continue; }

      const ul = t.match(/^[-•]\s+(.*)$/);
      const ol = t.match(/^\d+[.)]\s+(.*)$/);
      if (ul || ol) {
        const tipo = ul ? "ul" : "ol";
        if (lista !== tipo) { cerrar(); salida.push(`<${tipo}>`); lista = tipo; }
        salida.push(`<li>${inline(ul ? ul[1] : ol[1])}</li>`);
        continue;
      }
      if (lista) {
        const ultimo = salida[salida.length - 1];
        if (ultimo && ultimo.startsWith("<li>")) {
          salida[salida.length - 1] = ultimo.replace(/<\/li>$/, ` ${inline(t)}</li>`);
          continue;
        }
        salida.push(`</${lista}>`);
        lista = null;
      }
      parrafo.push(inline(t));
    }
    cerrar();
    return salida.join("");
  }

  /* ------------------------------------------------------------------ */
  /* Fuentes, reglas y auditoría                                         */
  /* ------------------------------------------------------------------ */
  function fuentesHTML(fuentes) {
    if (!fuentes || !fuentes.length) return "";
    return `<div class="fuentes">${fuentes.map((f) => {
      const score = typeof f.score === "number" ? ` · score ${f.score.toFixed(4)}` : "";
      const cita = f.cita ? `<p class="fuente__extracto">${esc(f.cita)}</p>` : "";
      const extracto = f.extracto ? `<p class="fuente__extracto">${esc(f.extracto)}</p>` : "";
      return `<div class="fuente">
        <span class="fuente__cita">${esc(f.etiqueta || "F")}</span>
        <div>
          <strong>${esc(f.archivo || "—")}</strong>
          <span class="fuente__loc">${esc(f.localizador || "—")}${score}</span>
          ${cita}${extracto}
        </div>
      </div>`;
    }).join("")}</div>`;
  }

  const ESTADOS = {
    aplicada: ["Aplicada", "aplicada"],
    alternativa: ["Alternativa", "alternativa"],
    datos_faltantes: ["Datos faltantes", "datos_faltantes"],
    no_configurada: ["Sin configurar", "no_configurada"],
    conflicto: ["Conflicto", "conflicto"],
  };

  function reglaHTML(regla) {
    const [textoEstado, claseEstado] = ESTADOS[regla.estado] || [regla.estado, "datos_faltantes"];
    const condiciones = regla.condiciones || [];
    const filas = condiciones.map((c) => {
      const marca = c.resultado === true
        ? '<span class="ok">cumple</span>'
        : c.resultado === false
          ? '<span class="no">no cumple</span>'
          : '<span class="nd">sin dato</span>';
      return `<tr>
        <td>${esc(c.campo)}</td>
        <td>${esc(c.operador)}</td>
        <td>${formatearValor(c.esperado)}</td>
        <td>${formatearValor(c.actual)}</td>
        <td>${marca}</td>
        <td>${esc(c.origen === "parametro" ? `parámetro ${c.parametro || ""}` : "hecho")}</td>
      </tr>`;
    }).join("");

    const tabla = filas
      ? `<table class="tabla-condiciones">
          <thead><tr><th>Campo</th><th>Op.</th><th>Esperado</th><th>Actual</th><th>Resultado</th><th>Origen</th></tr></thead>
          <tbody>${filas}</tbody>
        </table>`
      : "";

    const fuente = regla.fuente && regla.fuente.archivo
      ? `<p class="regla__fuente">Fuente: ${esc(regla.fuente.archivo)} · ${esc(regla.fuente.localizador || "")}</p>`
      : "";

    return `<div class="regla">
      <div class="regla__cabecera">
        <span class="estado estado--${claseEstado}">${esc(textoEstado)}</span>
        <span class="regla__id">${esc(regla.id)}</span>
        <span class="regla__nombre">${esc(regla.nombre)}</span>
      </div>
      ${regla.mensaje ? `<p class="regla__mensaje">${esc(regla.mensaje)}</p>` : ""}
      ${tabla}
      ${fuente}
    </div>`;
  }

  function trazaHTML(reglas) {
    const relevantes = (reglas || []).filter((r) => r.estado !== "no_aplica");
    if (!relevantes.length) return "";
    return `<div class="traza">${relevantes.map(reglaHTML).join("")}</div>`;
  }

  function auditoriaHTML(datos) {
    const fuentes = datos.fuentes || [];
    const reglas = (datos.reglas || []).filter((r) => r.estado !== "no_aplica");
    if (!fuentes.length && !reglas.length) return "";

    const partes = [];
    if (fuentes.length) {
      partes.push(`<div class="audit__bloque"><h4>Fuentes verificadas</h4>${fuentesHTML(fuentes)}</div>`);
    }
    if (reglas.length) {
      partes.push(`<div class="audit__bloque"><h4>Trazabilidad de reglas</h4>${trazaHTML(reglas)}</div>`);
    }
    const cuenta = [fuentes.length ? `${fuentes.length} fuente(s)` : "", reglas.length ? `${reglas.length} regla(s)` : ""]
      .filter(Boolean).join(" · ");

    return `<details class="audit">
      <summary>Ver fuentes verificadas <span class="cite">[F#]</span> y trazabilidad de reglas
        <span class="audit__count">${cuenta}</span>
      </summary>
      <div class="audit__content">${partes.join("")}</div>
    </details>`;
  }

  /* ------------------------------------------------------------------ */
  /* Chat                                                                */
  /* ------------------------------------------------------------------ */
  const AVATAR_AGENTE = `<span class="avatar avatar--agent" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M18.5 15.5l.7 2 2 .7-2 .7-.7 2-.7-2-2-.7 2-.7z"/></svg></span>`;
  const AVATAR_USUARIO = `<span class="avatar avatar--user" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="8.5" r="3.2"/><path d="M5 20c.8-3.4 3.6-5.2 7-5.2s6.2 1.8 7 5.2"/></svg></span>`;

  function etiquetaRuta(ruta) {
    if (/experto/i.test(ruta || "")) return ["Sistema Experto", "experto"];
    if (/procedimiento/i.test(ruta || "")) return ["Procedimiento", "procedimiento"];
    if (/rag|documental/i.test(ruta || "")) return ["Consulta RAG", "rag"];
    return [ruta || "Asistente", "neutra"];
  }

  function agregarTurno(rol, metaHTML, cuerpoHTML) {
    const articulo = document.createElement("article");
    articulo.className = `turno turno--${rol}`;
    if (rol === "usuario") {
      articulo.innerHTML = `<div class="turno__content">
          <div class="turno__meta">${metaHTML}</div>
          ${cuerpoHTML}
        </div>${AVATAR_USUARIO}`;
    } else {
      articulo.innerHTML = `${AVATAR_AGENTE}
        <div class="turno__content">
          <div class="turno__meta">${metaHTML}</div>
          ${cuerpoHTML}
        </div>`;
    }
    cajaMensajes.appendChild(articulo);
    cajaMensajes.scrollTop = cajaMensajes.scrollHeight;
    return articulo;
  }

  function turnoUsuario(pregunta) {
    return agregarTurno(
      "usuario",
      `<span class="turno__autor">Tú</span><time>${hora()}</time>`,
      `<div class="bubble bubble--usuario"><p>${esc(pregunta)}</p></div>`
    );
  }

  function turnoAgente(metaHTML, cuerpoHTML) {
    return agregarTurno("agente", metaHTML, cuerpoHTML);
  }

  function indicador() {
    return turnoAgente(
      `<span class="turno__autor">Agente ASI</span><time>${hora()}</time>`,
      `<div class="bubble"><span class="indicador"><span class="dots"><i></i><i></i><i></i></span>Consultando reglamentos y reglas…</span></div>`
    );
  }

  function renderRespuesta(datos) {
    const [etiqueta, clase] = etiquetaRuta(datos.ruta || datos.modo);
    const motor = datos.llm_usado
      ? "Redactado con IA generativa"
      : "Respuesta determinística";

    const meta = `<span class="route route--${clase}">${esc(etiqueta)}</span>
      <span class="turno__motor">${motor}</span>
      <time>${hora()}</time>`;

    const aviso = datos.aviso ? `<p class="aviso">${esc(datos.aviso)}</p>` : "";
    const cuerpo = `<div class="bubble">${markdown(datos.respuesta || "")}${aviso}</div>${auditoriaHTML(datos)}`;
    turnoAgente(meta, cuerpo);
  }

  async function enviarPregunta(texto) {
    if (estado.enviando) return;
    const pregunta = String(texto ?? $("#pregunta").value).trim();
    if (!pregunta) return;

    $("#sugerencias").classList.add("oculta");
    turnoUsuario(pregunta);
    $("#pregunta").value = "";
    ajustarTextarea();
    const espera = indicador();

    estado.enviando = true;
    $("#boton-enviar").disabled = true;

    try {
      const cuerpo = { pregunta };
      if ($("#usar-perfil").checked) {
        const hechos = leerFormulario();
        if (Object.keys(hechos).length) cuerpo.hechos = hechos;
      }
      const datos = await api("/api/chat", { method: "POST", body: JSON.stringify(cuerpo) });
      espera.remove();
      renderRespuesta(datos);
    } catch (error) {
      espera.remove();
      turnoAgente(
        `<span class="route route--neutra">Aviso</span><time>${hora()}</time>`,
        `<div class="bubble"><p class="aviso aviso--error">No se pudo completar la consulta: ${esc(error.message)}</p></div>`
      );
    } finally {
      estado.enviando = false;
      $("#boton-enviar").disabled = false;
      $("#pregunta").focus();
    }
  }

  function ajustarTextarea() {
    const area = $("#pregunta");
    area.style.height = "auto";
    area.style.height = `${Math.min(area.scrollHeight, 132)}px`;
  }

  /* ------------------------------------------------------------------ */
  /* Contexto del estudiante                                             */
  /* ------------------------------------------------------------------ */
  const CAMPOS = [
    { grupo: "Solicitud", clave: "solicitud.tipo", etiqueta: "Trámite", tipo: "select", ancho: true,
      opciones: [["", "Sin dato"], ["practica", "Práctica"], ["cancelacion", "Cancelación"], ["grado", "Grado"], ["matricula_inicial", "Matrícula inicial"]] },
    { grupo: "Créditos", clave: "creditos.aprobados", etiqueta: "Créditos aprobados", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.totales", etiqueta: "Créditos del plan", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.profesionales_aprobados", etiqueta: "Aprobados del componente", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.profesionales_totales", etiqueta: "Totales del componente", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.resultantes", etiqueta: "Créditos resultantes", tipo: "numero", min: 0, max: 400, solo: ["cancelacion"] },
    { grupo: "Periodo", clave: "periodo.pct_transcurrido", etiqueta: "Periodo transcurrido (%)", tipo: "numero", min: 0, max: 100, ancho: true, solo: ["cancelacion"] },
    { grupo: "Solicitud", clave: "solicitud.aprobacion_consejo", etiqueta: "Aprobación del Consejo", tipo: "booleano", ancho: true, solo: ["cancelacion"] },
    { grupo: "Asignatura", clave: "asignatura.nota", etiqueta: "Nota de la asignatura", tipo: "numero", min: 0, max: 5, paso: 0.1, solo: ["", "nota"] },
    { grupo: "Asignatura", clave: "asignatura.evaluaciones_ordinarias", etiqueta: "Evaluaciones presentadas", tipo: "numero", min: 0, max: 30, solo: ["", "nota"] },
    { grupo: "Estudiante", clave: "estudiante.matriculado", etiqueta: "Matrícula vigente", tipo: "booleano", ancho: true, solo: ["practica", "grado"] },
    { grupo: "Matrícula", clave: "documentos.identidad", etiqueta: "Documento de identidad", tipo: "booleano", solo: ["matricula_inicial"] },
    { grupo: "Matrícula", clave: "documentos.registro_civil", etiqueta: "Registro civil", tipo: "booleano", solo: ["matricula_inicial"] },
    { grupo: "Matrícula", clave: "pago.realizado", etiqueta: "Pago realizado", tipo: "booleano", ancho: true, solo: ["matricula_inicial"] },
    { grupo: "Grado", clave: "requisitos.adicionales", etiqueta: "Requisitos adicionales cumplidos", tipo: "booleano", ancho: true, solo: ["grado"] },
  ];

  function campoHTML(campo) {
    const id = `f-${campo.clave.replace(/\./g, "-")}`;
    const atributos = `id="${id}" data-clave="${campo.clave}" data-tipo="${campo.tipo}"`;
    const clases = `field${campo.ancho ? " field--ancho" : ""}`;
    if (campo.tipo === "select" || campo.tipo === "booleano") {
      const opciones = campo.tipo === "booleano"
        ? [["", "Sin dato"], ["true", "Sí"], ["false", "No"]]
        : campo.opciones;
      return `<label class="${clases}" data-grupo="${campo.grupo}" data-campo="${campo.clave}" for="${id}">
        <span>${esc(campo.etiqueta)}</span>
        <select ${atributos}>${opciones.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("")}</select>
      </label>`;
    }
    return `<label class="${clases}" data-grupo="${campo.grupo}" data-campo="${campo.clave}" for="${id}">
      <span>${esc(campo.etiqueta)}</span>
      <input type="number" inputmode="decimal" step="${campo.paso ?? 1}" min="${campo.min ?? ""}" max="${campo.max ?? ""}" ${atributos}>
    </label>`;
  }

  function construirFormulario() {
    const contenedor = $("#campos-perfil");
    const grupos = new Map();
    for (const campo of CAMPOS) {
      if (!grupos.has(campo.grupo)) grupos.set(campo.grupo, []);
      grupos.get(campo.grupo).push(campo);
    }
    contenedor.innerHTML = Array.from(grupos.entries()).map(([grupo, campos]) => `
      <fieldset data-grupo="${esc(grupo)}">
        <legend>${esc(grupo)}</legend>
        ${campos.map(campoHTML).join("")}
      </fieldset>`).join("");

    contenedor.addEventListener("input", () => { marcarEditado(); programarEvaluacion(); });
    contenedor.addEventListener("change", (evento) => {
      marcarEditado();
      if (evento.target.dataset.clave === "solicitud.tipo") actualizarVisibilidad();
      programarEvaluacion(0);
    });
  }

  function marcarEditado() {
    if (estado.perfilId === null) return;
    estado.perfilId = null;
    $("#selector-perfil").value = "";
    $("#descripcion-perfil").textContent =
      "Perfil editado en vivo: el motor evalúa exactamente los datos del formulario.";
  }

  function actualizarVisibilidad() {
    const tipo = ($("#campos-perfil [data-clave='solicitud.tipo']") || {}).value ?? "";
    $$("#campos-perfil label[data-campo]").forEach((etiqueta) => {
      const campo = CAMPOS.find((c) => c.clave === etiqueta.dataset.campo);
      const visible = !campo?.solo || campo.solo.includes(tipo);
      etiqueta.hidden = !visible;
    });
    $$("#campos-perfil fieldset").forEach((fieldset) => {
      const visibles = $$("label[data-campo]", fieldset).filter((l) => !l.hidden);
      fieldset.hidden = visibles.length === 0;
    });
  }

  function aplanar(objeto, prefijo = "", salida = {}) {
    for (const [clave, valor] of Object.entries(objeto || {})) {
      const nombre = `${prefijo}${clave}`;
      if (valor && typeof valor === "object" && !Array.isArray(valor)) aplanar(valor, `${nombre}.`, salida);
      else salida[nombre] = valor;
    }
    return salida;
  }

  function asignarRuta(objeto, ruta, valor) {
    const partes = ruta.split(".");
    let actual = objeto;
    partes.forEach((parte, indice) => {
      if (indice === partes.length - 1) actual[parte] = valor;
      else { actual[parte] = actual[parte] || {}; actual = actual[parte]; }
    });
  }

  function leerFormulario() {
    const hechos = {};
    $$("#campos-perfil [data-clave]").forEach((el) => {
      if (el.closest("label")?.hidden) return;
      const valor = el.value.trim();
      if (valor === "") return;
      let convertido = valor;
      if (el.dataset.tipo === "numero") {
        const n = Number(valor);
        convertido = Number.isFinite(n) ? n : valor;
      } else if (el.dataset.tipo === "booleano") {
        convertido = valor === "true";
      }
      asignarRuta(hechos, el.dataset.clave, convertido);
    });
    return hechos;
  }

  function rellenarFormulario(hechos) {
    const planos = aplanar(hechos || {});
    $$("#campos-perfil [data-clave]").forEach((el) => {
      const valor = planos[el.dataset.clave];
      el.value = valor === undefined || valor === null ? "" : String(valor);
    });
    actualizarVisibilidad();
  }

  function renderResultado(datos) {
    const contenedor = $("#resultado-perfil");
    const resultado = datos.resultado || {};
    const reglas = resultado.reglas || [];
    const aplicadas = reglas.filter((r) => r.estado === "aplicada" || r.estado === "alternativa");

    const decisiones = aplicadas
      .filter((r) => r.conclusion && r.conclusion.campo)
      .map((r) => {
        const etiqueta = (datos.etiquetas || {})[r.conclusion.campo] || r.conclusion.campo;
        const valor = r.conclusion.valor;
        const clase = valor === true ? "si" : valor === false ? "no" : "duda";
        const texto = valor === true ? "Sí" : valor === false ? "No" : String(valor);
        return `<li class="decision decision--${clase}">
          <span>${esc(etiqueta)}</span><strong>${esc(texto)}</strong>
        </li>`;
      }).join("");

    const faltantes = resultado.faltantes || [];
    const bloqueFaltantes = faltantes.length
      ? `<p class="faltantes">Faltan datos; el motor no los inventa:</p>
         <div class="etiquetas-faltantes">${faltantes.map((f) => `<span class="etiqueta-faltante">${esc(f)}</span>`).join("")}</div>`
      : "";

    const noConfiguradas = resultado.no_configuradas || [];
    const bloqueConfig = noConfiguradas.length
      ? `<p class="aviso">Umbrales sin configurar: ${noConfiguradas.map(esc).join(", ")}.</p>`
      : "";

    const traza = trazaHTML(reglas);

    contenedor.innerHTML = `
      <p class="resultado__titulo">Decisión del motor de reglas</p>
      ${decisiones ? `<ul class="decisiones">${decisiones}</ul>` : '<p class="faltantes">Ninguna regla concluyó con estos datos.</p>'}
      ${bloqueFaltantes}
      ${bloqueConfig}
      ${traza ? `<details class="mini-traza"><summary>Ver trazabilidad de reglas</summary>${traza}</details>` : ""}
    `;
  }

  let temporizadorEval = null;
  function programarEvaluacion(retardo = 380) {
    window.clearTimeout(temporizadorEval);
    temporizadorEval = window.setTimeout(evaluarPerfil, retardo);
  }

  async function evaluarPerfil() {
    const hechos = leerFormulario();
    if (!Object.keys(hechos).length) {
      $("#resultado-perfil").innerHTML =
        '<p class="aviso">Escribe al menos un dato o elige un perfil de ejemplo.</p>';
      return;
    }
    const turno = ++estado.turnoEvaluacion;
    const boton = $("#boton-evaluar");
    boton.disabled = true;
    $("#resultado-perfil").innerHTML =
      '<div class="cargando-texto"><span class="spinner"></span>Evaluando reglas…</div>';
    try {
      const datos = await api("/api/evaluar", { method: "POST", body: JSON.stringify({ hechos }) });
      if (turno !== estado.turnoEvaluacion) return;
      renderResultado(datos);
    } catch (error) {
      if (turno === estado.turnoEvaluacion) {
        $("#resultado-perfil").innerHTML = `<p class="aviso aviso--error">${esc(error.message)}</p>`;
      }
    } finally {
      if (turno === estado.turnoEvaluacion) boton.disabled = false;
    }
  }

  function aplicarPerfil(id) {
    estado.perfilId = id;
    const perfil = estado.perfiles.find((p) => p.id === id);
    if (!perfil) {
      $("#descripcion-perfil").textContent =
        "Sin perfil: el chat responde en modo general. Ajusta los datos para probar decisiones con reglas.";
      rellenarFormulario({});
      $("#resultado-perfil").innerHTML = "";
      return;
    }
    rellenarFormulario(perfil.hechos);
    $("#descripcion-perfil").textContent = perfil.descripcion || "";
    evaluarPerfil();
  }

  async function cargarPerfiles() {
    try {
      const datos = await api("/api/perfiles");
      estado.perfiles = datos.perfiles || [];
      const selector = $("#selector-perfil");
      selector.innerHTML = '<option value="">Sin perfil / Consulta general</option>' + estado.perfiles
        .map((p) => `<option value="${esc(p.id)}">${esc(p.id)}</option>`)
        .join("");
      const inicial = estado.perfiles.some((p) => p.id === "practica_ok") ? "practica_ok" : "";
      selector.value = inicial;
      aplicarPerfil(inicial);
    } catch (error) {
      $("#descripcion-perfil").textContent = `No se pudieron cargar los perfiles: ${error.message}`;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Contexto: mostrar / ocultar                                          */
  /* ------------------------------------------------------------------ */
  function alternarContexto(mostrar) {
    $("#app").classList.toggle("contexto-oculto", !mostrar);
    $("#toggle-contexto").setAttribute("aria-expanded", String(mostrar));
    $("#overlay").hidden = !(mostrar && MOVIL.matches);
  }

  function contextoVisible() {
    return !$("#app").classList.contains("contexto-oculto");
  }

  /* ------------------------------------------------------------------ */
  /* Modales                                                             */
  /* ------------------------------------------------------------------ */
  function abrirModal(nombre) {
    const dialogo = $(`#modal-${nombre}`);
    if (!dialogo) return;
    if (nombre === "reglas") cargarReglas();
    if (nombre === "corpus") cargarCorpus();
    if (!dialogo.open) dialogo.showModal();
    if (nombre === "resumen") window.setTimeout(() => $("#tema").focus(), 50);
  }

  function conectarModales() {
    $$("[data-modal]").forEach((boton) => {
      boton.addEventListener("click", () => abrirModal(boton.dataset.modal));
    });
    $$(".modal").forEach((dialogo) => {
      $$("[data-close]", dialogo).forEach((boton) => boton.addEventListener("click", () => dialogo.close()));
      dialogo.addEventListener("click", (evento) => {
        if (evento.target === dialogo) dialogo.close();
      });
    });
  }

  /* ---------------------------- Resumidor ---------------------------- */
  async function resumir(tema) {
    const consulta = String(tema ?? $("#tema").value).trim();
    if (!consulta) return;

    const contenedor = $("#resultado-resumen");
    contenedor.innerHTML = '<div class="cargando-texto"><span class="spinner"></span>Buscando en los documentos y resumiendo…</div>';

    try {
      const datos = await api("/api/resumen", { method: "POST", body: JSON.stringify({ tema: consulta }) });
      const llm = datos.modo === "llm";
      const meta = [
        llm ? '<span class="route route--experto">Resumen con IA generativa</span>' : '<span class="route route--procedimiento">Resumen extractivo local</span>',
        `<span class="route route--neutra">${datos.tokens_contexto} tokens</span>`,
        datos.truncado ? '<span class="route route--procedimiento">Contexto truncado</span>' : "",
      ].join("");

      contenedor.innerHTML = `
        <div class="resumen-cabecera">${meta}</div>
        <div class="resumen-texto">${markdown(datos.resumen || "Sin resultados.")}</div>
        ${datos.aviso ? `<p class="aviso">${esc(datos.aviso)}</p>` : ""}
        <p class="resumen-meta">Consulta: «${esc(datos.consulta)}» · ${(datos.fragmentos || []).length} fragmento(s) usados.</p>
        ${(datos.fragmentos || []).length ? `<details class="audit"><summary>Ver fuentes verificadas <span class="cite">[F#]</span><span class="audit__count">${datos.fragmentos.length} fuente(s)</span></summary><div class="audit__content">${fuentesHTML(datos.fragmentos)}</div></details>` : ""}
      `;
    } catch (error) {
      contenedor.innerHTML = `<p class="aviso aviso--error">${esc(error.message)}</p>`;
    }
  }

  /* ------------------------------ Reglas ----------------------------- */
  function resolverParametro(parametros, ruta) {
    return String(ruta || "").split(".").reduce((valor, parte) => (
      valor && typeof valor === "object" ? valor[parte] : undefined
    ), parametros);
  }

  function renderReglas(datos) {
    const reglas = datos.reglas || [];
    $("#lista-reglas").innerHTML = reglas.map((regla) => {
      const umbrales = (regla.requiere || [])
        .filter((c) => c.parametro)
        .map((c) => `<span class="umbral">${esc(c.parametro)} = ${esc(resolverParametro(datos.parametros, c.parametro) ?? "sin configurar")}</span>`)
        .join("");
      const fuente = regla.fuente && regla.fuente.archivo
        ? `<p class="regla__fuente">Fuente: ${esc(regla.fuente.archivo)} · ${esc(regla.fuente.localizador || "")}</p>`
        : "";
      return `<article class="ficha-regla">
        <div class="ficha-regla__cabecera">
          <span class="ficha-regla__id">${esc(regla.id)}</span>
          <span class="route route--neutra">prioridad ${regla.prioridad ?? 0}</span>
        </div>
        <h3>${esc(regla.nombre)}</h3>
        <p>${esc(regla.descripcion || "")}</p>
        ${umbrales ? `<div class="umbrales">${umbrales}</div>` : ""}
        ${fuente}
      </article>`;
    }).join("");

    const parametros = [];
    const recorrer = (objeto, prefijo = "") => {
      for (const [clave, valor] of Object.entries(objeto || {})) {
        if (clave.startsWith("_")) continue;
        const ruta = `${prefijo}${clave}`;
        if (valor && typeof valor === "object") recorrer(valor, `${ruta}.`);
        else parametros.push([ruta, valor]);
      }
    };
    recorrer(datos.parametros);

    const pendientes = datos.parametros_pendientes || [];
    $("#tabla-parametros").innerHTML = `
      <h3 class="subtitulo">Umbrales institucionales</h3>
      <table class="tabla">
        <thead><tr><th>Parámetro</th><th>Valor</th></tr></thead>
        <tbody>${parametros.map(([ruta, valor]) => `<tr><td>${esc(ruta)}</td><td class="num">${esc(valor ?? "sin configurar")}</td></tr>`).join("")}</tbody>
      </table>
      ${pendientes.length
        ? `<p class="aviso">Umbrales pendientes: ${pendientes.map(esc).join(", ")}.</p>`
        : '<p class="nota-pie">Todos los umbrales están documentados en el corpus.</p>'}
      <h3 class="subtitulo">Procedimientos administrativos</h3>
      <table class="tabla">
        <thead><tr><th>ID</th><th>Procedimiento</th><th>Pasos</th></tr></thead>
        <tbody>${(datos.procedimientos || []).map((p) => `<tr><td>${esc(p.id)}</td><td>${esc(p.nombre)}</td><td class="num">${(p.pasos || []).length}</td></tr>`).join("")}</tbody>
      </table>
    `;
  }

  async function cargarReglas() {
    if (estado.reglasCargadas) return;
    $("#lista-reglas").innerHTML = '<div class="cargando-texto"><span class="spinner"></span>Cargando reglas…</div>';
    try {
      const datos = await api("/api/reglas");
      renderReglas(datos);
      estado.reglasCargadas = true;
    } catch (error) {
      $("#lista-reglas").innerHTML = `<p class="aviso aviso--error">${esc(error.message)}</p>`;
    }
  }

  /* ------------------------------ Corpus ----------------------------- */
  function renderCorpus(datos) {
    const resumen = datos.resumen || {};
    $("#resumen-corpus").innerHTML = `
      <div class="dato"><strong>${numero(resumen.archivos)}</strong><span>documentos</span></div>
      <div class="dato"><strong>${numero(resumen.paginas_pdf)}</strong><span>páginas PDF</span></div>
      <div class="dato"><strong>${numero(resumen.unidades)}</strong><span>unidades</span></div>
      <div class="dato"><strong>${numero(resumen.caracteres)}</strong><span>caracteres</span></div>
    `;

    $("#tabla-documentos").innerHTML = `
      <table class="tabla">
        <thead><tr><th>Documento</th><th>Formato</th><th>Unidades</th><th>Caracteres</th></tr></thead>
        <tbody>${(datos.documentos || []).map((d) => `
          <tr><td>${esc(d.archivo)}</td><td>${esc(d.formato)}</td>
          <td class="num">${numero(d.unidades)}</td><td class="num">${numero(d.caracteres)}</td></tr>`).join("")}</tbody>
      </table>`;

    $("#tabla-configuraciones").innerHTML = `
      <table class="tabla">
        <thead><tr><th>ID</th><th>Recuperación</th><th>Fragmento</th><th>k</th></tr></thead>
        <tbody>${(datos.configuraciones || []).map((c) => `
          <tr>
            <td>${esc(c.id)} ${c.es_produccion ? '<span class="route route--experto">producción</span>' : ""}</td>
            <td>${esc(c.tipo_recuperacion)}</td>
            <td class="num">${c.chunk_tokens}/${c.chunk_overlap}</td>
            <td class="num">${c.k}</td>
          </tr>`).join("")}</tbody>
      </table>`;
  }

  async function cargarCorpus() {
    if (estado.corpusCargado) return;
    $("#resumen-corpus").innerHTML = '<div class="cargando-texto"><span class="spinner"></span>Cargando corpus…</div>';
    try {
      const datos = await api("/api/corpus");
      renderCorpus(datos);
      estado.corpusCargado = true;
    } catch (error) {
      $("#resumen-corpus").innerHTML = `<p class="aviso aviso--error">${esc(error.message)}</p>`;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Estado del sistema                                                  */
  /* ------------------------------------------------------------------ */
  async function cargarEstado() {
    try {
      const datos = await api("/api/estado");
      const llm = $("#texto-llm");
      const indice = $("#texto-indice");
      llm.textContent = datos.llm_disponible
        ? `IA generativa · ${datos.modelo_llm}`
        : "Modo local (sin clave)";
      $("#estado-llm").classList.toggle("status--alerta", !datos.llm_disponible);
      indice.textContent = datos.indice_disponible ? "Índice vectorial listo" : "Índice en la primera consulta";
      $("#estado-indice").classList.toggle("status--alerta", !datos.indice_disponible);
    } catch {
      $("#texto-llm").textContent = "Servidor sin respuesta";
      $("#texto-indice").textContent = "Revisa la consola";
      $("#estado-llm").classList.add("status--alerta");
      $("#estado-indice").classList.add("status--alerta");
    }
  }

  /* ------------------------------------------------------------------ */
  /* Eventos e inicio                                                    */
  /* ------------------------------------------------------------------ */
  function conectarEventos() {
    $("#form-chat").addEventListener("submit", (evento) => {
      evento.preventDefault();
      enviarPregunta();
    });

    $("#pregunta").addEventListener("input", ajustarTextarea);
    $("#pregunta").addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" && !evento.shiftKey) {
        evento.preventDefault();
        enviarPregunta();
      }
    });

    $$("#sugerencias .sugerencia").forEach((boton) => {
      boton.addEventListener("click", () => enviarPregunta(boton.textContent.trim()));
    });

    $("#selector-perfil").addEventListener("change", (evento) => aplicarPerfil(evento.target.value));
    $("#boton-evaluar").addEventListener("click", evaluarPerfil);
    $("#boton-limpiar").addEventListener("click", () => {
      estado.perfilId = null;
      $("#selector-perfil").value = "";
      rellenarFormulario({});
      $("#descripcion-perfil").textContent =
        "Sin perfil: el chat responde en modo general. Ajusta los datos para probar decisiones con reglas.";
      $("#resultado-perfil").innerHTML = "";
      $("#campos-perfil [data-clave]")?.focus();
    });

    $("#toggle-contexto").addEventListener("click", () => alternarContexto(!contextoVisible()));
    $("#cerrar-contexto").addEventListener("click", () => alternarContexto(false));
    $("#overlay").addEventListener("click", () => alternarContexto(false));

    MOVIL.addEventListener("change", (evento) => {
      if (evento.matches) alternarContexto(false);
      else { alternarContexto(true); $("#overlay").hidden = true; }
    });

    $("#form-resumen").addEventListener("submit", (evento) => {
      evento.preventDefault();
      resumir();
    });
    $$(".sugerencia--tema").forEach((boton) => {
      boton.addEventListener("click", () => {
        $("#tema").value = boton.textContent.trim();
        resumir(boton.textContent);
      });
    });

    document.addEventListener("keydown", (evento) => {
      if (evento.key === "Escape" && contextoVisible() && MOVIL.matches) alternarContexto(false);
    });
  }

  function iniciar() {
    construirFormulario();
    conectarEventos();
    conectarModales();
    alternarContexto(!MOVIL.matches);
    cargarEstado();
    cargarPerfiles();
    window.setTimeout(() => $("#pregunta").focus(), 200);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
