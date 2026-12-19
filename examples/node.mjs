// Pleosa MCP server from Node.js 18+ (built-in fetch, no dependencies).
// Run: PLEOSA_API_KEY=... node node.mjs
import { randomUUID } from "node:crypto";

const URL_ = "https://www.pleosa.com/api/v1/mcp";
const VERSION = "2025-11-25";
const KEY = process.env.PLEOSA_API_KEY;
if (!KEY) throw new Error("Set PLEOSA_API_KEY first (Settings -> Developer on pleosa.com).");

let nextId = 1;
async function rpc(method, params) {
  const response = await fetch(URL_, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${KEY}`,
      "Content-Type": "application/json",
      Accept: "application/json",
      "MCP-Protocol-Version": VERSION,
    },
    body: JSON.stringify({ jsonrpc: "2.0", id: nextId++, method, params }),
  });
  const message = await response.json();
  if (message.error) throw new Error(`${message.error.code}: ${message.error.message}`);
  return message.result;
}

// A tool answer: structuredContent when the client's protocol version has it, else the JSON text.
function toolData(result) {
  const data = result.structuredContent ?? JSON.parse(result.content[0].text);
  if (result.isError) throw new Error(`Tool refused: ${JSON.stringify(data)}`);
  return data;
}

const callTool = async (name, args) => toolData(await rpc("tools/call", { name, arguments: args }));

console.log("initialize:", (await rpc("initialize", {
  protocolVersion: VERSION,
  capabilities: {},
  clientInfo: { name: "node-example", version: "1.0.0" },
})).serverInfo);

console.log("tools:", (await rpc("tools/list")).tools.map((tool) => tool.name));

const job = await callTool("generate", {
  capability: "text-to-image",
  input: { prompt: "a green glass bottle on wet stone", engine: "flash", resolution: "2K" },
  idempotency_key: randomUUID(), // reuse the same value if you retry this call
});
console.log("started:", job); // job_id, status "processing", credits_charged

for (;;) {
  await new Promise((resolve) => setTimeout(resolve, 3000));
  const state = await callTool("get_job", { job_id: job.job_id });
  console.log("status:", state.status);
  if (state.status !== "processing") {
    console.log(state); // result holds the file addresses; credits_charged is what was kept
    break;
  }
}
