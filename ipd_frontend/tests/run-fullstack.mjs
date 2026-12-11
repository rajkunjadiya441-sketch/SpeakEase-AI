import fs from 'node:fs';
import path from 'node:path';
import net from 'node:net';
import { spawn, spawnSync } from 'node:child_process';

fs.mkdirSync('qa', { recursive: true });
await fetch('http://127.0.0.1:5173/', { signal: AbortSignal.timeout(3000) }).catch(() => {
  throw new Error('Start npm run dev on 127.0.0.1:5173 before run-fullstack.mjs.');
});
await fetch('http://127.0.0.1:8000/health', { signal: AbortSignal.timeout(3000) }).catch(() => {
  throw new Error('Start backend uvicorn on 127.0.0.1:8000 before run-fullstack.mjs.');
});

const listener = net.createServer();
await new Promise((resolve) => listener.listen(0, '127.0.0.1', resolve));
const port = listener.address().port;
await new Promise((resolve) => listener.close(resolve));

const chrome = spawn(
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  [
    '--headless',
    '--disable-gpu',
    '--no-first-run',
    '--no-default-browser-check',
    '--remote-debugging-port=' + port,
    '--user-data-dir=' + path.resolve('qa/cdp-fullstack-profile'),
    'http://127.0.0.1:5173/therapist/dashboard',
  ],
  { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'] }
);

let socket;
let id = 0;
const pending = new Map();
const delay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

try {
  let target;
  for (let i = 0; i < 100; i++) {
    try {
      const tabs = await (await fetch('http://127.0.0.1:' + port + '/json/list')).json();
      target = tabs.find((t) => t.type === 'page');
      if (target) break;
    } catch {}
    await delay(200);
  }
  if (!target) throw new Error('Headless Chrome did not expose a target page.');

  socket = new WebSocket(target.webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = reject;
  });
  socket.onmessage = (event) => {
    const msg = JSON.parse(event.data);
    if (msg.id) {
      const cb = pending.get(msg.id);
      pending.delete(msg.id);
      if (msg.error) cb.reject(new Error(JSON.stringify(msg.error)));
      else cb.resolve(msg.result);
    }
  };
  const command = (method, params = {}) =>
    new Promise((resolve, reject) => {
      const n = ++id;
      pending.set(n, { resolve, reject });
      socket.send(JSON.stringify({ id: n, method, params }));
    });
  const evalExpr = async (expression) => {
    const res = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (res.exceptionDetails) {
      throw new Error('Browser eval failed: ' + JSON.stringify(res.exceptionDetails));
    }
    return res.result?.value;
  };
  const waitForText = async (needle, timeoutMs = 10000) => {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
      const txt = await evalExpr('document.querySelector("main")?.textContent || ""');
      if (txt.includes(needle)) return txt;
      await delay(150);
    }
    const last = await evalExpr('document.querySelector("main")?.textContent || ""');
    throw new Error(`Timed out waiting for "${needle}". Got: ${last.slice(0, 300)}`);
  };

  await command('Page.enable');
  await command('Runtime.enable');

  // 1. Therapist Dashboard loads real seeded patients from backend DB
  await waitForText('Emma Watson');
  console.log('PASS: TherapistDashboard loaded seeded patients from backend API');

  // 2. Create a new patient on /therapist/patients and verify persistence across reload
  await command('Page.navigate', { url: 'http://127.0.0.1:5173/therapist/patients' });
  await waitForText('Patient Management');
  await evalExpr(`(() => {
    const btn = [...document.querySelectorAll('button')].find(b => b.textContent.includes('Add Patient'));
    btn.click();
  })()`);
  await delay(200);
  await evalExpr(`(() => {
    const setVal = (el, val) => {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
      setter.call(el, val);
      el.dispatchEvent(new Event('input', { bubbles: true }));
      el.dispatchEvent(new Event('change', { bubbles: true }));
    };
    const modal = [...document.querySelectorAll('form')].find(f => f.textContent.includes('Enroll Patient'));
    const inputs = [...modal.querySelectorAll('input')];
    setVal(inputs[0], 'Maya Lin');
    setVal(inputs[1], 'maya.lin@example.com');
    const submit = modal.querySelector('button[type="submit"]');
    submit.click();
  })()`);
  await waitForText('Maya Lin');
  // Reload browser page completely and verify Maya Lin persisted in DB
  await command('Page.reload', { ignoreCache: true });
  await waitForText('Maya Lin');
  console.log('PASS: Created patient persisted across full page reload');

  // 3. Exercise Generator: wait for patient list, pick Emma Watson (who has seeded targets), and surface 503 + library
  await command('Page.navigate', { url: 'http://127.0.0.1:5173/therapist/exercise-generator' });
  await waitForText('AI Exercise Generator');
  await waitForText('Maya Lin');
  await evalExpr(`(() => {
    const sel = document.querySelector('main select');
    const emmaOpt = [...sel.options].find(o => o.textContent.includes('Emma Watson'));
    const setter = Object.getOwnPropertyDescriptor(window.HTMLSelectElement.prototype, 'value').set;
    setter.call(sel, emmaOpt.value);
    sel.dispatchEvent(new Event('change', { bubbles: true }));
  })()`);
  await waitForText('Target ID:');
  await evalExpr(`(() => {
    const btn = [...document.querySelectorAll('button')].find(b => b.textContent.includes('Generate Structured Exercises'));
    btn.click();
  })()`);
  await waitForText('not configured');
  await waitForText('Predefined Exercise Library');
  console.log('PASS: ExerciseGeneratorPage displayed real 503 config error and library fallback options');

  // 4. Assignments page loads real approved/library exercises and assigns one to Maya Lin
  await command('Page.navigate', { url: 'http://127.0.0.1:5173/therapist/assignments' });
  await waitForText('Assign Speech Practice');
  await waitForText('/sh/ Sound Isolation');
  await evalExpr(`(() => {
    const card = [...document.querySelectorAll('main div')].find(d => d.textContent.includes('/sh/ Sound Isolation') && d.className.includes('cursor-pointer'));
    card.click();
  })()`);
  await delay(150);
  await evalExpr(`(() => {
    const btn = [...document.querySelectorAll('main button')].find(b => b.textContent.includes('Assign 1 Selected'));
    btn.click();
  })()`);
  await waitForText('Successfully assigned 1 exercise');
  console.log('PASS: ExerciseAssignmentPage assigned reusable library exercise to new patient');

  // 5. Patient Home & Practice: use PortalSwitcher to select Emma Watson and verify backend assignments + daily practice
  await command('Page.navigate', { url: 'http://127.0.0.1:5173/patient/home' });
  await waitForText('Daily Speech Practice');
  await evalExpr(`(() => {
    const switcherBtn = [...document.querySelectorAll('header button')].find(b => b.textContent.includes('▼'));
    switcherBtn.click();
  })()`);
  await delay(150);
  await evalExpr(`(() => {
    const emmaBtn = [...document.querySelectorAll('header button')].find(b => b.textContent.includes('Emma Watson'));
    emmaBtn.click();
  })()`);
  await waitForText('Emma');
  await waitForText("Today's Speech Practice");
  await command('Page.navigate', { url: 'http://127.0.0.1:5173/patient/practice' });
  await waitForText('My Practice Exercises');
  await waitForText('Word Mastery');
  console.log('PASS: PatientHomePage and AssignedPracticePage loaded real backend assignments and daily practice');
} finally {
  socket?.close();
  if (chrome.pid) {
    spawnSync('taskkill', ['/PID', String(chrome.pid), '/T', '/F'], { windowsHide: true, stdio: 'ignore' });
  }
}
