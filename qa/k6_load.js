import http from "k6/http";
import { check, sleep } from "k6";

export const options = {
  stages: [
    { duration: "30s", target: 2 },
    { duration: "1m", target: 5 },
    { duration: "30s", target: 0 },
  ],
  thresholds: {
    "http_req_failed": ["rate==0"],
    "http_req_duration{endpoint:pr01_ranking}": ["p(95)<3000"],
    "http_req_duration{endpoint:pr02_rag}": ["p(95)<10000"],
  },
};

const BASE = __ENV.BASE_URL || "http://127.0.0.1:8000/api/v1";
const EMAIL = __ENV.DEMO_EMAIL || "dra.sofia@vetassist.cl";
const PASSWORD = __ENV.DEMO_PASSWORD || "VetDemoLocal#2026";

export default function () {
  const loginRes = http.post(
    `${BASE}/auth/login`,
    JSON.stringify({ email: EMAIL, password: PASSWORD }),
    { headers: { "Content-Type": "application/json" } }
  );
  check(loginRes, { "login 200": (r) => r.status === 200 });

  const csrfCookie = loginRes.cookies.vetassist_csrf?.[0]?.value || "";
  const headers = {
    "Content-Type": "application/json",
    "X-CSRF-Token": csrfCookie,
  };

  const casosRes = http.get(`${BASE}/casos`);
  const casos = casosRes.json();
  if (Array.isArray(casos) && casos.length > 0) {
    const casoId = casos[0].id;

    const pr01 = http.post(`${BASE}/casos/${casoId}/sugerencias`, null, {
      headers,
      tags: { endpoint: "pr01_ranking" },
    });
    check(pr01, { "PR-01 status 200": (r) => r.status === 200 });

    const pr02 = http.post(
      `${BASE}/casos/${casoId}/chat`,
      JSON.stringify({ pregunta: "¿Cuáles son los signos del FLUTD felino?" }),
      { headers, tags: { endpoint: "pr02_rag" } }
    );
    check(pr02, { "PR-02 status 200": (r) => r.status === 200 });
  }

  sleep(1);
}
