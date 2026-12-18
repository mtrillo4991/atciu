// Abre la app pública con un navegador real para que Streamlit Community Cloud no la hiberne.
// No inicia sesión ni hace consultas: solo llega a la pantalla de ingreso.
// Uso: node scripts/despertar_app.js   (APP_URL y CANAL_NAVEGADOR son opcionales)
const { chromium } = require("playwright");

const URL_APP = process.env.APP_URL || "https://atciu-cygnus.streamlit.app";
const CANAL = process.env.CANAL_NAVEGADOR || undefined; // p. ej. "chrome" en una PC sin Chromium de Playwright

(async () => {
  const navegador = await chromium.launch({ channel: CANAL });
  try {
    const pagina = await navegador.newPage();
    await pagina.goto(URL_APP, { timeout: 180000 });
    await pagina.waitForTimeout(6000);
    const despertar = pagina.getByRole("button", { name: /get this app back up/i });
    if (await despertar.count()) {
      console.log("La app estaba hibernando: se despierta");
      await despertar.first().click();
    }
    const app = pagina.frameLocator('iframe[title="streamlitApp"]');
    await app.getByLabel("Usuario").waitFor({ timeout: 300000 });
    console.log("App activa: pantalla de ingreso visible");
  } finally {
    await navegador.close();
  }
})().catch((e) => { console.error(`No se pudo confirmar la app activa: ${String(e).split("\n")[0]}`); process.exit(1); });
