import test from "node:test";
import assert from "node:assert/strict";
import { createSaveWorkerClient } from "../save-worker-client.mjs";

class FakeWorker {
  messages = [];
  terminated = false;
  postError = null;
  postMessage(message, transfer) {
    if (this.postError) throw this.postError;
    this.messages.push({ message, transfer });
  }
  terminate() { this.terminated = true; }
  reply(data) { this.onmessage({ data }); }
}

function setup() {
  const workers = [];
  const client = createSaveWorkerClient(() => {
    const worker = new FakeWorker();
    workers.push(worker);
    return worker;
  });
  return { client, workers };
}

async function open(client, workers) {
  const buffer = new ArrayBuffer(16);
  const result = client.inspectLocalSave(buffer);
  const worker = workers.at(-1);
  const [{ message, transfer }] = worker.messages;
  assert.equal(message.type, "read");
  assert.equal(message.buffer, buffer);
  assert.deepEqual(transfer, [buffer]);
  worker.reply({ type: "result", requestId: message.requestId, result: { worlds: [] } });
  assert.deepEqual(await result, { worlds: [] });
  return worker;
}

test("request without an open reader rejects", async () => {
  const { client } = setup();
  await assert.rejects(client.askWorker({ type: "tunnels", worldId: 7 }),
    /Local save reader is not available/);
});

test("read transfers the original buffer and independent replies correlate by ID", async () => {
  const { client, workers } = setup();
  const worker = await open(client, workers);
  const first = client.askWorker({ type: "tunnels", worldId: 7 });
  const second = client.askWorker({ type: "coverage", worldIds: [7, 8] });
  const [, a, b] = worker.messages;
  assert.deepEqual(a.message, { type: "tunnels", worldId: 7, requestId: 2 });
  assert.deepEqual(b.message, { type: "coverage", worldIds: [7, 8], requestId: 3 });
  assert.deepEqual(a.transfer, []);
  worker.reply({ type: "result", requestId: 999, result: "unrelated" });
  worker.reply({ type: "coverage", requestId: b.message.requestId, result: [8] });
  worker.reply({ type: "tunnels", requestId: a.message.requestId, result: [7] });
  assert.deepEqual(await Promise.all([first, second]), [[7], [8]]);
});

test("explicit disposal terminates and rejects every pending request", async () => {
  const { client, workers } = setup();
  const worker = await open(client, workers);
  const a = client.askWorker({ type: "tunnels", worldId: 7 });
  const b = client.askWorker({ type: "search-index", worldIds: [7] });
  const rejected = Promise.all([assert.rejects(a, /Discarded/), assert.rejects(b, /Discarded/)]);
  client.disposeWorker("Discarded");
  await rejected;
  assert.equal(worker.terminated, true);
  await assert.rejects(client.askWorker({ type: "coverage", worldIds: [] }),
    /Local save reader is not available/);
  client.disposeWorker();
});

test("worker error replies reject only their matching request", async () => {
  const { client, workers } = setup();
  const worker = await open(client, workers);
  const a = client.askWorker({ type: "tunnels", worldId: 7 });
  const b = client.askWorker({ type: "coverage", worldIds: [7] });
  const rejected = assert.rejects(a, /Bad world/);
  worker.reply({ type: "error", requestId: 2, message: "Bad world" });
  worker.reply({ type: "coverage", requestId: 3, result: [] });
  await rejected;
  assert.deepEqual(await b, []);
  assert.equal(worker.terminated, false);
});

test("postMessage failure rejects and subsequent requests still work", async () => {
  const { client, workers } = setup();
  const worker = await open(client, workers);
  worker.postError = new Error("Transfer failed");
  await assert.rejects(client.askWorker({ type: "tunnels", worldId: 7 }), /Transfer failed/);
  worker.postError = null;
  const result = client.askWorker({ type: "search-index", worldIds: [7] });
  assert.equal(worker.messages.at(-1).message.requestId, 3);
  worker.reply({ type: "search-index", requestId: 3, result: [] });
  assert.deepEqual(await result, []);
});

test("reloading rejects old requests and stale callbacks cannot affect the new worker", async () => {
  const { client, workers } = setup();
  const old = await open(client, workers);
  const pending = client.askWorker({ type: "tunnels", worldId: 7 });
  const rejected = assert.rejects(pending, /Previous save closed/);
  const reading = client.inspectLocalSave(new ArrayBuffer(16));
  const current = workers.at(-1);
  assert.equal(old.terminated, true);
  await rejected;
  assert.equal(current.messages[0].message.requestId, 3);
  old.reply({ type: "result", requestId: 3, result: "stale" });
  old.onerror({ preventDefault() {} });
  old.onmessageerror();
  assert.equal(current.terminated, false);
  current.reply({ type: "result", requestId: 3, result: "new save" });
  assert.equal(await reading, "new save");
});

test("current worker load and invalid-message failures close the reader", async () => {
  const { client, workers } = setup();
  const reading = client.inspectLocalSave(new ArrayBuffer(16));
  const worker = workers.at(-1);
  let prevented = false;
  const rejected = assert.rejects(reading, /failed to load or execute/);
  worker.onerror({ preventDefault() { prevented = true; } });
  await rejected;
  assert.equal(prevented, true);
  assert.equal(worker.terminated, true);
  const second = client.inspectLocalSave(new ArrayBuffer(16));
  const rejectedSecond = assert.rejects(second, /returned invalid data/);
  workers.at(-1).onmessageerror();
  await rejectedSecond;
  assert.equal(workers.at(-1).terminated, true);
});
