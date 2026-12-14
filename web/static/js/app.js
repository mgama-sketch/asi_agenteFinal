/* ==========================================================================
   Agente ASI · lógica de la interfaz (JavaScript vanilla)
   Sin dependencias externas. Consume los endpoints de web/app.py.
   ========================================================================== */
(() => {
  "use strict";

  const $ = (sel, raiz = document) => raiz.querySelector(sel);
  const $$ = (sel, raiz = document) => Array.from(raiz.querySelectorAll(sel));

  const esc = (valor) =>
    String(valor ?? "").replace(/[&<>"']/g, (c) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    }[c]));

  const estado = { perfiles: [], perfilId: null, explorador: false };

  /* ------------------------------------------------------------------ */
  /* Utilidades                                                          */
  /* ------------------------------------------------------------------ */
  async function api(ruta, opciones = {}) {
    const respuesta = await fetch(ruta, {
      headers: { "Content-Type": "application/json" },
      ...opciones,
    });
    let datos = null;
    try {
      datos = await respuesta.json();
    } catch {
      datos = null;
    }
    if (!respuesta.ok) {
      const detalle = datos && datos.detail
        ? (typeof datos.detail === "string" ? datos.detail : JSON.stringify(datos.detail))
        : `Error HTTP ${respuesta.status}`;
      throw new Error(detalle);
    }
    return datos;
  }

  function insignia(texto, clase = "neutra") {
    return `<span class="insignia insignia--${clase}">${esc(texto)}</span>`;
  }

  function fijarInsignia(selector, texto, clase) {
    const el = $(selector);
    if (!el) return;
    el.className = `insignia insignia--${clase}`;
    el.textContent = texto;
  }

  function numero(valor) {
    return new Intl.NumberFormat("es-CO").format(valor ?? 0);
  }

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
      .replace(/\[(F\d+|R\d+|Paso \d+)\]/g, '<span class="cita">$1</span>')
      .replace(/(^|[^*])\*([^*\n]+)\*/g, "$1<em>$2</em>");
  }

  function markdown(texto) {
    const lineas = esc(texto).split(/\r?\n/);
    const salida = [];
    let lista = null;
    let parrafo = [];

    const cerrar = () => {
      if (lista) {
        salida.push(`</${lista}>`);
        lista = null;
      }
      if (parrafo.length) {
        salida.push(`<p>${parrafo.join("<br>")}</p>`);
        parrafo = [];
      }
    };

    for (const linea of lineas) {
      const t = linea.trim();
      if (!t) {
        cerrar();
        continue;
      }
      if (/^-{3,}$/.test(t)) {
        cerrar();
        salida.push("<hr>");
        continue;
      }
      const ul = t.match(/^[-•]\s+(.*)$/);
      const ol = t.match(/^\d+[.)]\s+(.*)$/);
      if (ul || ol) {
        const tipo = ul ? "ul" : "ol";
        if (lista !== tipo) {
          cerrar();
          salida.push(`<${tipo}>`);
          lista = tipo;
        }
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
  /* Fuentes y traza                                                     */
  /* ------------------------------------------------------------------ */
  function fuentesHTML(fuentes) {
    if (!fuentes || !fuentes.length) return "";
    const items = fuentes.map((f) => {
      const score = typeof f.score === "number" ? ` · score ${f.score.toFixed(4)}` : "";
      const cita = f.cita ? `<br><em>${esc(f.cita)}</em>` : "";
      const extracto = f.extracto ? `<p class="extracto">${esc(f.extracto)}</p>` : "";
      return `<li><span class="cita">${esc(f.etiqueta || "F")}</span>
        <strong>${esc(f.archivo || "—")}</strong> · ${esc(f.localizador || "—")}${score}${cita}${extracto}</li>`;
    }).join("");
    return `<details class="desplegable">
      <summary>Fuentes citadas <span class="contador">${fuentes.length}</span></summary>
      <ul class="fuentes">${items}</ul>
    </details>`;
  }

  const ESTADOS = {
    aplicada: ["Aplicada", "verde"],
    alternativa: ["Alternativa", "ambar"],
    datos_faltantes: ["Datos faltantes", "ambar"],
    no_configurada: ["Sin configurar", "rojo"],
    conflicto: ["Conflicto", "rojo"],
  };

  function reglaHTML(regla) {
    const [textoEstado, claseEstado] = ESTADOS[regla.estado] || [regla.estado, "neutra"];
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
        ${insignia(textoEstado, claseEstado)}
        <span class="regla__id">${esc(regla.id)}</span>
        <span class="regla__nombre">${esc(regla.nombre)}</span>
      </div>
      ${regla.mensaje ? `<p class="regla__mensaje">${esc(regla.mensaje)}</p>` : ""}
      ${tabla}
      ${fuente}
    </div>`;
  }

  function trazaHTML(reglas, abierta = false) {
    const relevantes = (reglas || []).filter((r) => r.estado !== "no_aplica");
    if (!relevantes.length) return "";
    return `<details class="desplegable"${abierta ? " open" : ""}>
      <summary>Traza de reglas evaluadas <span class="contador">${relevantes.length}</span></summary>
      <div class="traza">${relevantes.map(reglaHTML).join("")}</div>
    </details>`;
  }

  /* ------------------------------------------------------------------ */
  /* Chat                                                                */
  /* ------------------------------------------------------------------ */
  const cajaMensajes = $("#mensajes");

  function agregarMensaje(tipo, contenido) {
    const articulo = document.createElement("article");
    articulo.className = `mensaje mensaje--${tipo}`;
    const autor = tipo === "usuario" ? "Tú" : tipo === "error" ? "Aviso" : "Agente ASI";
    articulo.innerHTML = `<div class="mensaje__autor">${autor}</div>
      <div class="mensaje__cuerpo">${contenido}</div>`;
    cajaMensajes.appendChild(articulo);
    cajaMensajes.scrollTop = cajaMensajes.scrollHeight;
    return articulo;
  }

  function renderRespuesta(datos) {
    let claseRuta = "ambar";
    if (datos.modo === "experto" || datos.modo === "experto_sin_datos") claseRuta = "verde";
    else if (datos.modo === "procedimiento") claseRuta = "azul";

    const llm = datos.llm_usado
      ? insignia("Redactado por LLM", "neutra")
      : insignia("Determinístico / extractivo", "neutra");

    const html = `
      <div class="mensaje__meta">
        ${insignia(datos.ruta || "RAG", claseRuta)}
        ${llm}
        ${datos.dominio && datos.dominio !== "general" ? insignia(`Dominio: ${datos.dominio}`, "neutra") : ""}
      </div>
      ${markdown(datos.respuesta || "")}
      ${datos.aviso ? `<p class="aviso">${esc(datos.aviso)}</p>` : ""}
      ${fuentesHTML(datos.fuentes)}
      ${trazaHTML(datos.reglas)}
    `;
    agregarMensaje("sistema", html);
  }

  async function enviarPregunta(texto) {
    const pregunta = String(texto ?? $("#pregunta").value).trim();
    if (!pregunta) return;

    agregarMensaje("usuario", `<p>${esc(pregunta)}</p>`);
    $("#pregunta").value = "";
    const espera = agregarMensaje(
      "sistema",
      '<div class="cargando">Consultando reglas, procedimientos y documentos…</div>'
    );
    fijarInsignia("#insignia-chat", "Consultando…", "ambar");
    $("#boton-enviar").disabled = true;

    try {
      const cuerpo = { pregunta };
      const hechos = leerFormulario();
      if ($("#usar-perfil").checked && Object.keys(hechos).length) cuerpo.hechos = hechos;
      const datos = await api("/api/chat", { method: "POST", body: JSON.stringify(cuerpo) });
      espera.remove();
      renderRespuesta(datos);
      fijarInsignia("#insignia-chat", "Respuesta lista", "verde");
    } catch (error) {
      espera.remove();
      agregarMensaje(
        "error",
        `<p>No se pudo completar la consulta.</p><p class="tenue">${esc(error.message)}</p>`
      );
      fijarInsignia("#insignia-chat", "Error", "rojo");
    } finally {
      $("#boton-enviar").disabled = false;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Perfil estudiantil                                                  */
  /* ------------------------------------------------------------------ */
  const CAMPOS = [
    { grupo: "Solicitud", clave: "solicitud.tipo", etiqueta: "Trámite solicitado", tipo: "select",
      opciones: [["", "Sin dato"], ["practica", "Práctica"], ["cancelacion", "Cancelación"], ["grado", "Grado"], ["matricula_inicial", "Matrícula inicial"]] },
    { grupo: "Solicitud", clave: "solicitud.aprobacion_consejo", etiqueta: "Aprobación del Consejo de Facultad", tipo: "booleano" },
    { grupo: "Créditos", clave: "creditos.aprobados", etiqueta: "Créditos aprobados", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.totales", etiqueta: "Créditos totales del plan", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.profesionales_aprobados", etiqueta: "Aprobados del componente profesional", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.profesionales_totales", etiqueta: "Totales del componente profesional", tipo: "numero", min: 0, max: 400 },
    { grupo: "Créditos", clave: "creditos.resultantes", etiqueta: "Créditos resultantes (cancelación)", tipo: "numero", min: 0, max: 400 },
    { grupo: "Periodo", clave: "periodo.pct_transcurrido", etiqueta: "Porcentaje del periodo transcurrido (%)", tipo: "numero", min: 0, max: 100 },
    { grupo: "Asignatura", clave: "asignatura.nota", etiqueta: "Nota de la asignatura", tipo: "numero", min: 0, max: 5, paso: 0.1 },
    { grupo: "Asignatura", clave: "asignatura.evaluaciones_ordinarias", etiqueta: "Evaluaciones ordinarias presentadas", tipo: "numero", min: 0, max: 30 },
    { grupo: "Estudiante", clave: "estudiante.matriculado", etiqueta: "Matrícula vigente", tipo: "booleano" },
    { grupo: "Matrícula", clave: "documentos.identidad", etiqueta: "Documento de identidad", tipo: "booleano" },
    { grupo: "Matrícula", clave: "documentos.registro_civil", etiqueta: "Registro civil", tipo: "booleano" },
    { grupo: "Matrícula", clave: "pago.realizado", etiqueta: "Pago de matrícula realizado", tipo: "booleano" },
    { grupo: "Grado", clave: "requisitos.adicionales", etiqueta: "Requisitos adicionales de grado", tipo: "booleano" },
  ];

  function campoHTML(campo) {
    const id = `f-${campo.clave.replace(/\./g, "-")}`;
    const atributos = `id="${id}" data-clave="${campo.clave}" data-tipo="${campo.tipo}"`;
    if (campo.tipo === "select" || campo.tipo === "booleano") {
      const opciones = campo.tipo === "booleano"
        ? [["", "Sin dato"], ["true", "Sí"], ["false", "No"]]
        : campo.opciones;
      return `<label class="campo" for="${id}">
        <span>${esc(campo.etiqueta)}</span>
        <select ${atributos}>${opciones.map(([v, t]) => `<option value="${esc(v)}">${esc(t)}</option>`).join("")}</select>
      </label>`;
    }
    const paso = campo.paso ?? 1;
    return `<label class="campo" for="${id}">
      <span>${esc(campo.etiqueta)}</span>
      <input type="number" inputmode="decimal" step="${paso}" min="${campo.min ?? ""}" max="${campo.max ?? ""}" ${atributos}>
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
      <fieldset>
        <legend>${esc(grupo)}</legend>
        ${campos.map(campoHTML).join("")}
      </fieldset>`).join("");

    contenedor.addEventListener("input", () => marcarEditado());
    contenedor.addEventListener("change", () => marcarEditado());
  }

  function marcarEditado() {
    if (estado.perfilId === null) return;
    estado.perfilId = null;
    $("#selector-perfil").value = "";
    $("#descripcion-perfil").textContent =
      "Perfil editado en vivo: el motor evalúa exactamente los datos del formulario.";
  }

  function aplanar(objeto, prefijo = "", salida = {}) {
    for (const [clave, valor] of Object.entries(objeto || {})) {
      const nombre = `${prefijo}${clave}`;
      if (valor && typeof valor === "object" && !Array.isArray(valor)) {
        aplanar(valor, `${nombre}.`, salida);
      } else {
        salida[nombre] = valor;
      }
    }
    return salida;
  }

  function asignarRuta(objeto, ruta, valor) {
    const partes = ruta.split(".");
    let actual = objeto;
    partes.forEach((parte, indice) => {
      if (indice === partes.length - 1) {
        actual[parte] = valor;
      } else {
        actual[parte] = actual[parte] || {};
        actual = actual[parte];
      }
    });
  }

  function leerFormulario() {
    const hechos = {};
    $$("#campos-perfil [data-clave]").forEach((el) => {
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
  }

  function renderResultado(datos) {
    const contenedor = $("#resultado-perfil");
    const resultado = datos.resultado || {};
    const reglas = resultado.reglas || [];
    const aplicadas = reglas.filter((r) => r.estado === "aplicada" || r.estado === "alternativa");

    const veredictos = aplicadas
      .filter((r) => r.conclusion && r.conclusion.campo)
      .map((r) => {
        const etiqueta = (datos.etiquetas || {})[r.conclusion.campo] || r.conclusion.campo;
        const valor = r.conclusion.valor;
        const clase = valor === true ? "si" : valor === false ? "no" : "duda";
        const texto = valor === true ? "Sí" : valor === false ? "No" : String(valor);
        return `<li class="veredicto veredicto--${clase}">
          <div><strong>${esc(etiqueta)}</strong><span>${esc(texto)}</span></div>
        </li>`;
      }).join("");

    const faltantes = resultado.faltantes || [];
    const etiquetasFaltantes = faltantes.length
      ? `<p class="tenue" style="font-size:.8rem;margin:.2rem 0 .35rem">Datos faltantes (el motor no los inventa):</p>
         <div class="etiquetas-faltantes">${faltantes.map((f) => `<span class="etiqueta-faltante">${esc(f)}</span>`).join("")}</div>`
      : "";

    const noConfiguradas = resultado.no_configuradas || [];
    const avisoConfig = noConfiguradas.length
      ? `<p class="aviso">Umbrales sin configurar: ${noConfiguradas.map(esc).join(", ")}.</p>`
      : "";

    contenedor.innerHTML = `
      <div class="mensaje__meta">
        ${insignia("Motor de reglas", "verde")}
        ${insignia(`${aplicadas.length} regla(s) concluyente(s)`, "neutra")}
      </div>
      ${veredictos ? `<ul class="veredictos">${veredictos}</ul>` : '<p class="tenue">Ninguna regla concluyó con estos datos.</p>'}
      ${etiquetasFaltantes}
      ${avisoConfig}
      ${trazaHTML(reglas, true)}
    `;
  }

  let turnoEvaluacion = 0;

  async function evaluarPerfil() {
    const hechos = leerFormulario();
    if (!Object.keys(hechos).length) {
      $("#resultado-perfil").innerHTML =
        '<p class="aviso">Escriba al menos un dato o elija un perfil de ejemplo.</p>';
      return;
    }
    const turno = ++turnoEvaluacion;
    const boton = $("#boton-evaluar");
    boton.disabled = true;
    $("#resultado-perfil").innerHTML = '<div class="cargando">Evaluando reglas…</div>';
    try {
      const datos = await api("/api/evaluar", { method: "POST", body: JSON.stringify({ hechos }) });
      if (turno !== turnoEvaluacion) return; // llegó una respuesta más reciente
      renderResultado(datos);
    } catch (error) {
      if (turno === turnoEvaluacion) {
        $("#resultado-perfil").innerHTML = `<p class="aviso">${esc(error.message)}</p>`;
      }
    } finally {
      if (turno === turnoEvaluacion) boton.disabled = false;
    }
  }

  function aplicarPerfil(id) {
    estado.perfilId = id;
    const perfil = estado.perfiles.find((p) => p.id === id);
    if (!perfil) {
      $("#descripcion-perfil").textContent = "Elige un perfil o edita los campos para probar un caso propio.";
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
      selector.innerHTML = '<option value="">Personalizado</option>' + estado.perfiles
        .map((p) => `<option value="${esc(p.id)}">${esc(p.id)}</option>`)
        .join("");
      const inicial = estado.perfiles.some((p) => p.id === "practica_ok")
        ? "practica_ok"
        : estado.perfiles[0]?.id;
      if (inicial) {
        selector.value = inicial;
        aplicarPerfil(inicial);
      }
    } catch (error) {
      $("#descripcion-perfil").textContent = `No se pudieron cargar los perfiles: ${error.message}`;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Resumidor                                                           */
  /* ------------------------------------------------------------------ */
  async function resumir(tema) {
    const consulta = String(tema ?? $("#tema").value).trim();
    if (!consulta) return;

    const contenedor = $("#resultado-resumen");
    contenedor.innerHTML = '<div class="cargando">Buscando en los documentos y resumiendo…</div>';
    fijarInsignia("#insignia-resumen", "Consultando…", "ambar");

    try {
      const datos = await api("/api/resumen", { method: "POST", body: JSON.stringify({ tema: consulta }) });
      const llm = datos.modo === "llm";
      const meta = [
        llm ? insignia("Resumen con LLM", "verde") : insignia("Resumen extractivo local", "ambar"),
        insignia(`${datos.tokens_contexto} tokens de contexto`, "neutra"),
        datos.truncado ? insignia("Contexto truncado", "ambar") : "",
        llm && datos.tiempo_generacion_s ? insignia(`${datos.tiempo_generacion_s.toFixed(2)} s`, "neutra") : "",
      ].join("");

      contenedor.innerHTML = `
        <div class="resumen-cabecera">${meta}</div>
        <div class="resumen-texto">${markdown(datos.resumen || "Sin resultados.")}</div>
        ${datos.aviso ? `<p class="aviso">${esc(datos.aviso)}</p>` : ""}
        ${fuentesHTML(datos.fragmentos)}
        <p class="resumen-meta">Consulta: «${esc(datos.consulta)}» · ${(datos.fragmentos || []).length} fragmento(s) usados.</p>
      `;
      fijarInsignia("#insignia-resumen", llm ? "Resumen con LLM" : "Modo extractivo", llm ? "verde" : "ambar");
    } catch (error) {
      contenedor.innerHTML = `<p class="aviso">${esc(error.message)}</p>`;
      fijarInsignia("#insignia-resumen", "Error", "rojo");
    }
  }

  /* ------------------------------------------------------------------ */
  /* Explorador de reglas y corpus                                       */
  /* ------------------------------------------------------------------ */
  function resolverParametro(parametros, ruta) {
    return String(ruta || "").split(".").reduce((valor, parte) => (
      valor && typeof valor === "object" ? valor[parte] : undefined
    ), parametros);
  }

  function renderReglas(datos) {
    const reglas = datos.reglas || [];
    $("#insignia-reglas").textContent = `${reglas.length} reglas · ${(datos.procedimientos || []).length} procedimientos`;

    $("#lista-reglas").innerHTML = reglas.map((regla) => {
      const umbrales = (regla.requiere || [])
        .filter((c) => c.parametro)
        .map((c) => {
          const valor = resolverParametro(datos.parametros, c.parametro);
          return `<span class="umbral">${esc(c.parametro)} = ${esc(valor ?? "sin configurar")}</span>`;
        }).join("");
      const fuente = regla.fuente && regla.fuente.archivo
        ? `<p class="regla__fuente">Fuente: ${esc(regla.fuente.archivo)} · ${esc(regla.fuente.localizador || "")}</p>`
        : "";
      return `<article class="ficha-regla">
        <div class="ficha-regla__cabecera">
          <span class="ficha-regla__id">${esc(regla.id)}</span>
          ${insignia(`prioridad ${regla.prioridad ?? 0}`, "neutra")}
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
        <tbody>${parametros.map(([ruta, valor]) => `
          <tr><td>${esc(ruta)}</td><td class="num">${esc(valor ?? "sin configurar")}</td></tr>`).join("")}
        </tbody>
      </table>
      ${pendientes.length
        ? `<p class="aviso">Umbrales pendientes: ${pendientes.map(esc).join(", ")}. Las reglas que dependen de ellos quedan como «sin configurar».</p>`
        : '<p class="tenue" style="font-size:.8rem;margin-top:.5rem">Todos los umbrales están documentados en el corpus.</p>'}
      <h3 class="subtitulo">Procedimientos administrativos</h3>
      <table class="tabla">
        <thead><tr><th>ID</th><th>Procedimiento</th><th>Pasos</th></tr></thead>
        <tbody>${(datos.procedimientos || []).map((p) => `
          <tr><td>${esc(p.id)}</td><td>${esc(p.nombre)}</td><td class="num">${(p.pasos || []).length}</td></tr>`).join("")}
        </tbody>
      </table>
    `;
  }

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
          <td class="num">${numero(d.unidades)}</td><td class="num">${numero(d.caracteres)}</td></tr>`).join("")}
        </tbody>
      </table>`;

    $("#tabla-configuraciones").innerHTML = `
      <table class="tabla">
        <thead><tr><th>ID</th><th>Recuperación</th><th>Fragmento</th><th>k</th></tr></thead>
        <tbody>${(datos.configuraciones || []).map((c) => `
          <tr>
            <td>${esc(c.id)} ${c.es_produccion ? insignia("producción", "verde") : ""}</td>
            <td>${esc(c.tipo_recuperacion)}</td>
            <td class="num">${c.chunk_tokens}/${c.chunk_overlap}</td>
            <td class="num">${c.k}</td>
          </tr>`).join("")}
        </tbody>
      </table>`;
  }

  async function cargarExplorador() {
    if (estado.explorador) return;
    estado.explorador = true;
    try {
      const [reglas, corpus] = await Promise.all([api("/api/reglas"), api("/api/corpus")]);
      renderReglas(reglas);
      renderCorpus(corpus);
    } catch (error) {
      $("#lista-reglas").innerHTML = `<p class="aviso">${esc(error.message)}</p>`;
      estado.explorador = false;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Pestañas y estado general                                           */
  /* ------------------------------------------------------------------ */
  function activarPanel(nombre) {
    $$(".pestana").forEach((boton) => {
      const activo = boton.dataset.panel === nombre;
      boton.classList.toggle("activa", activo);
      boton.setAttribute("aria-selected", String(activo));
    });
    $$(".panel").forEach((panel) => panel.classList.toggle("activo", panel.id === `panel-${nombre}`));
    if (nombre === "explorador") cargarExplorador();
  }

  async function cargarEstado() {
    try {
      const datos = await api("/api/estado");
      const chipLlm = $("#chip-llm");
      chipLlm.textContent = datos.llm_disponible
        ? `IA generativa: ${datos.modelo_llm}`
        : "IA generativa: modo local (sin clave)";
      chipLlm.classList.toggle("chip--alerta", !datos.llm_disponible);

      const chipIndice = $("#chip-indice");
      chipIndice.textContent = datos.indice_disponible
        ? "Índice vectorial: listo"
        : "Índice vectorial: se construye en la primera consulta";
      chipIndice.classList.toggle("chip--alerta", !datos.indice_disponible);

      $("#chip-corpus").textContent =
        `Corpus: ${datos.corpus.archivos} documentos · ${datos.corpus.paginas_pdf} páginas PDF`;
    } catch (error) {
      $("#chip-llm").textContent = "Servidor sin respuesta";
      $("#chip-indice").textContent = error.message;
    }
  }

  /* ------------------------------------------------------------------ */
  /* Eventos e inicio                                                    */
  /* ------------------------------------------------------------------ */
  function conectarEventos() {
    $$(".pestana").forEach((boton) => {
      boton.addEventListener("click", () => activarPanel(boton.dataset.panel));
    });

    $("#form-chat").addEventListener("submit", (evento) => {
      evento.preventDefault();
      enviarPregunta();
    });

    $("#pregunta").addEventListener("keydown", (evento) => {
      if (evento.key === "Enter" && !evento.shiftKey) {
        evento.preventDefault();
        enviarPregunta();
      }
    });

    $$("#sugerencias .sugerencia").forEach((boton) => {
      boton.addEventListener("click", () => {
        $("#pregunta").value = boton.textContent.trim();
        enviarPregunta(boton.textContent);
      });
    });

    $("#selector-perfil").addEventListener("change", (evento) => {
      aplicarPerfil(evento.target.value);
    });

    $("#boton-evaluar").addEventListener("click", evaluarPerfil);

    $("#boton-limpiar").addEventListener("click", () => {
      estado.perfilId = null;
      $("#selector-perfil").value = "";
      rellenarFormulario({});
      $("#descripcion-perfil").textContent =
        "Elige un perfil o edita los campos para probar un caso propio.";
      $("#resultado-perfil").innerHTML = "";
      $("#campos-perfil [data-clave]")?.focus();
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
  }

  function iniciar() {
    construirFormulario();
    conectarEventos();
    cargarEstado();
    cargarPerfiles();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
