import { expect, test } from "@playwright/test";
import Ajv2020 from "ajv/dist/2020.js";
import addFormats from "ajv-formats";

const plannedOperations = [
  ["get", "/api/activities/{activity_id}", 200, [404]],
  ["get", "/api/me", 200, [401, 403]],
  ["get", "/api/scheduling", 200, [401, 403, 422]],
  ["post", "/api/scheduling", 201, [401, 403, 409, 422]],
  ["get", "/api/scheduling/setup", 200, [401, 403, 422]],
  ["get", "/api/scheduling/{cycle_id}", 200, [401, 403, 404]],
  ["put", "/api/scheduling/{cycle_id}/my-response", 200, [401, 403, 404, 409, 422]],
  ["get", "/api/organizer/activity-candidates", 200, [401, 403, 422]],
  ["post", "/api/organizer/activities", 201, [401, 403, 404, 409, 422]],
];

for (const path of ["/health", "/health/db"]) {
  test(`GET ${path} returns the health response`, async ({ request }) => {
    const response = await request.get(path);
    expect(response.status()).toBe(200);
    expect(response.headers()["content-type"]).toContain("application/json");
    expect(await response.json()).toEqual({ status: "ok" });
  });
}

test("Worker rejects unsupported methods and unknown API paths", async ({ request }) => {
  const unsupported = await request.post("/health");
  expect(unsupported.status()).toBe(405);
  expect(unsupported.headers().allow).toBe("GET");

  const unknown = await request.get("/api/ci-unknown", {
    headers: { accept: "text/html", "sec-fetch-mode": "navigate" },
  });
  expect(unknown.status()).toBe(404);
  expect(await unknown.json()).toEqual({ detail: "Not Found" });
});

test("GET /api/activities returns the requested month", async ({ request }) => {
  const month = "2027-01";
  const response = await request.get("/api/activities", { params: { month } });
  expect(response.status()).toBe(200);
  expect(await response.json()).toEqual({ month, items: [], notes: [] });
});

test("GET /api/activities rejects a missing or invalid month", async ({ request }) => {
  const missingMonth = await request.get("/api/activities");
  expect(missingMonth.status()).toBe(422);

  for (const month of ["2027-00", "2027-13", "2027-1"]) {
    const response = await request.get("/api/activities", { params: { month } });
    expect(response.status(), month).toBe(422);
  }
});

test("OpenAPI documents implemented routes and validates planned examples", async ({ request }) => {
  const response = await request.get("/openapi.json");
  expect(response.status()).toBe(200);
  const document = await response.json();
  expect(document.openapi).toMatch(/^3\.1\./);
  expect(document.paths["/health"].get.responses["200"]).toBeDefined();
  expect(document.paths["/health/db"].get.responses["200"]).toBeDefined();

  const activityList = document.paths["/api/activities"].get;
  const month = activityList.parameters.find(({ name }) => name === "month");
  expect(month).toMatchObject({ in: "query", required: true, schema: { type: "string" } });
  expect(activityList.responses["200"]).toBeDefined();
  expect(activityList.responses["422"]).toBeDefined();

  expect(document.components.securitySchemes.CloudflareAccess).toMatchObject({
    type: "apiKey",
    in: "cookie",
    name: "CF_Authorization",
  });

  const ajv = new Ajv2020({ strict: false, allErrors: true });
  addFormats(ajv);
  const documentedPlans = Object.values(document.paths)
    .flatMap(Object.values)
    .filter((operation) => operation?.["x-implementation-status"] === "planned");
  expect(documentedPlans).toHaveLength(plannedOperations.length);

  for (const [method, path, success, errors] of plannedOperations) {
    const label = `${method.toUpperCase()} ${path}`;
    const operation = document.paths[path]?.[method];
    expect(operation, label).toBeDefined();
    expect(operation["x-implementation-status"], label).toBe("planned");
    expect(operation.description, label).toContain("仕様案（未実装）");
    expect(operation.security, label).toEqual(errors.includes(401) ? [{ CloudflareAccess: [] }] : undefined);

    const parameters = operation.parameters ?? [];
    for (const [, name] of path.matchAll(/\{([^}]+)\}/g)) {
      expect(parameters, label).toContainEqual(expect.objectContaining({ name, in: "path", required: true }));
    }
    for (const { name, schema, example } of parameters) {
      const validate = ajv.compile(schema);
      expect(validate(example), `${label} ${name}: ${ajv.errorsText(validate.errors)}`).toBe(true);
    }

    const payloads = [success, ...errors].map((status) => [String(status), operation.responses[status]]);
    if (method !== "get") {
      expect(operation.requestBody?.required, label).toBe(true);
      payloads.push(["request", operation.requestBody]);
    }
    for (const [kind, payload] of payloads) {
      const description = `${label} ${kind}`;
      const content = payload?.content?.["application/json"];
      expect(content?.schema, description).toBeDefined();
      const validate = ajv.compile({ ...content.schema, components: document.components });
      const examples = "example" in content
        ? [content.example]
        : Object.values(content.examples ?? {}).map(({ value }) => value);
      expect(examples.length, description).toBeGreaterThan(0);
      for (const example of examples) {
        expect(validate(example), `${description}: ${ajv.errorsText(validate.errors)}`).toBe(true);
      }
    }
  }
});

test("planned operations return 404 from the Worker", async ({ request }) => {
  for (const [method, path] of plannedOperations) {
    const url = path.replace(/\{[^}]+\}/g, "ci-example");
    const response = await request.fetch(url, { method });
    expect(response.status(), `${method.toUpperCase()} ${url}`).toBe(404);
    expect(await response.json()).toEqual({ detail: "Not Found" });
  }
});
