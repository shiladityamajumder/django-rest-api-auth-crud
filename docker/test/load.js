// Measures the production stack, one kind of request at a time. See test.env for the commands.
import http from 'k6/http';
import { check, fail, sleep } from 'k6';

const API = 'https://localhost/api/v1';
const SECONDS = 12;
const ACCOUNT = { email: `load-${Date.now()}@example.com`, password: 'correct-horse-battery' };
const NAMES = ['create', 'list', 'search', 'login'];

const scenarios = {};
const thresholds = { checks: ['rate==1'] };
NAMES.forEach((name, i) => {
  scenarios[name] = {
    executor: 'constant-vus',
    exec: name,
    vus: 16,
    duration: `${SECONDS}s`,
    startTime: `${i * (SECONDS + 1)}s`,
    gracefulStop: '1s',
  };
  // A threshold makes k6 report each scenario separately.
  thresholds[`http_req_duration{scenario:${name}}`] = ['p(95)<2000'];
  thresholds[`http_reqs{scenario:${name}}`] = ['count>0'];
});

export const options = {
  scenarios,
  thresholds,
  insecureSkipTLSVerify: true,
  summaryTrendStats: ['med', 'p(95)', 'p(99)'],
};

const json = (token) => ({
  headers: { 'Content-Type': 'application/json', ...(token && { Authorization: `Bearer ${token}` }) },
});
const post = (path, body, token) => http.post(`${API}${path}`, JSON.stringify(body), json(token));

export function setup() {
  post('/auth/register/', ACCOUNT);
  let message;
  for (let i = 0; i < 40 && !message; i++) {
    sleep(0.5);
    message = http.get(`http://mail:8025/api/v1/search?query=to:${ACCOUNT.email}`).json('messages.0.ID');
  }
  const text = http.get(`http://mail:8025/api/v1/message/${message}`).json('Text');
  const [, uid, token] = text.match(/uid=([^&\s]+)&token=([^&\s]+)/) || fail('No verification email');
  post('/auth/email/verify/', { uid, token });
  return { token: post('/auth/login/', ACCOUNT).json('access'), account: ACCOUNT };
}

const succeeds = (response, status) => check(response, { 'expected status': (r) => r.status === status });

export function create({ token }) {
  succeeds(post('/articles/', { title: 'Load test', body: 'x'.repeat(500) }, token), 201);
}
export function list({ token }) {
  succeeds(http.get(`${API}/articles/`, json(token)), 200);
}
export function search({ token }) {
  succeeds(http.get(`${API}/articles/?search=load`, json(token)), 200);
}
export function login({ account }) {
  succeeds(post('/auth/login/', account), 200);
}

export function handleSummary({ metrics }) {
  const cell = (value) => String(value).padStart(10);
  const lines = NAMES.map((name) => {
    const time = metrics[`http_req_duration{scenario:${name}}`].values;
    const rate = metrics[`http_reqs{scenario:${name}}`].values.count / SECONDS;
    return name.padEnd(8) + [rate, time.med, time['p(95)'], time['p(99)']].map((v) => cell(Math.round(v))).join('');
  });
  const failed = metrics.checks.values.fails;
  const header = 'request ' + ['per sec', 'median ms', 'p95 ms', 'p99 ms'].map(cell).join('');
  return { stdout: [header, ...lines, `failed requests: ${failed}`, ''].join('\n') };
}
