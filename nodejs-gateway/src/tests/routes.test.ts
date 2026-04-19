/**
 * Integration-style tests for Express routes using supertest.
 * Python Agent calls are intercepted by axios-mock-adapter.
 */

import request from 'supertest';
import axios from 'axios';
import MockAdapter from 'axios-mock-adapter';
import { createApp } from '../app';

const app = createApp();
let mock: MockAdapter;

beforeEach(() => {
  mock = new MockAdapter(axios);
});

afterEach(() => {
  mock.restore();
  delete process.env.USE_PYTHON_AGENT;
  delete process.env.PYTHON_AGENT_URL;
});

// ---------------------------------------------------------------------------
// GET /health
// ---------------------------------------------------------------------------

describe('GET /health', () => {
  it('returns 200 with python_agent=disabled when flag is off', async () => {
    const res = await request(app).get('/health');
    expect(res.status).toBe(200);
    expect(res.body.status).toBe('ok');
    expect(res.body.python_agent).toBe('disabled');
  });

  it('returns 200 with python_agent=up when flag is on and agent is up', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onGet('http://mock-agent/health').reply(200, { status: 'ok' });
    const res = await request(app).get('/health');
    expect(res.status).toBe(200);
    expect(res.body.python_agent).toBe('up');
  });

  it('returns 502 with python_agent=down when flag is on and agent is down', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onGet('http://mock-agent/health').networkError();
    const res = await request(app).get('/health');
    expect(res.status).toBe(502);
    expect(res.body.python_agent).toBe('down');
  });
});

// ---------------------------------------------------------------------------
// POST /internal/feishu/message
// ---------------------------------------------------------------------------

describe('POST /internal/feishu/message', () => {
  it('returns stub response when flag is off', async () => {
    const res = await request(app)
      .post('/internal/feishu/message')
      .send({ content: 'hello' });
    expect(res.status).toBe(200);
    expect(res.body.ok).toBe(true);
    expect(res.body.mode).toBe('stub');
  });

  it('delegates to python agent when flag is on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/routing/decide').reply(200, {
      job_type: 'tech',
      sub_type: 'backend',
      level: 'senior',
      locale: 'zh',
      channel: 'social',
      expected_skills: ['github_scan'],
      forbidden_skills: [],
      confidence: 0.9,
    });
    const res = await request(app)
      .post('/internal/feishu/message')
      .send({ content: '后端工程师岗位描述' });
    expect(res.status).toBe(200);
    expect(res.body.ok).toBe(true);
    expect(res.body.routing.job_type).toBe('tech');
  });

  it('forwards resume field when provided with flag on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/routing/decide').reply(200, {
      job_type: 'tech', sub_type: 'backend', level: 'senior',
      locale: 'zh', channel: 'social', expected_skills: [], forbidden_skills: [], confidence: 0.9,
    });
    const res = await request(app)
      .post('/internal/feishu/message')
      .send({ content: '后端岗位', resume: '3年Python经验' });
    expect(res.status).toBe(200);
  });

  it('returns 502 when agent call fails with flag on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/routing/decide').networkError();
    const res = await request(app)
      .post('/internal/feishu/message')
      .send({ content: 'test' });
    expect(res.status).toBe(502);
    expect(res.body.ok).toBe(false);
  });
});

// ---------------------------------------------------------------------------
// POST /internal/feishu/interactive
// ---------------------------------------------------------------------------

describe('POST /internal/feishu/interactive', () => {
  it('returns stub response when flag is off', async () => {
    const res = await request(app)
      .post('/internal/feishu/interactive')
      .send({ action: 'click' });
    expect(res.status).toBe(200);
    expect(res.body.ok).toBe(true);
    expect(res.body.mode).toBe('stub');
  });

  it('delegates to python agent when flag is on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/jd/label').reply(200, {
      job_type: 'product',
      sub_type: 'pm',
      level: 'middle',
      locale: 'zh',
      channel: 'social',
      reasoning: '产品经理',
      confidence: 0.8,
    });
    const res = await request(app)
      .post('/internal/feishu/interactive')
      .send({ jd_text: '产品经理岗位招聘' });
    expect(res.status).toBe(200);
    expect(res.body.label.job_type).toBe('product');
  });

  it('handles missing jd_text body with flag on (defaults to empty string)', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/jd/label').reply(200, {
      job_type: 'ops', sub_type: 'other', level: 'middle',
      locale: 'zh', channel: 'social', reasoning: '', confidence: 0.5,
    });
    const res = await request(app)
      .post('/internal/feishu/interactive')
      .send({});
    expect(res.status).toBe(200);
  });

  it('returns 502 when agent call fails with flag on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    process.env.PYTHON_AGENT_URL = 'http://mock-agent';
    mock.onPost('http://mock-agent/jd/label').networkError();
    const res = await request(app)
      .post('/internal/feishu/interactive')
      .send({ jd_text: 'test' });
    expect(res.status).toBe(502);
  });
});

// ---------------------------------------------------------------------------
// GET /internal/feishu/auth
// ---------------------------------------------------------------------------

describe('GET /internal/feishu/auth', () => {
  it('returns challenge when query param present', async () => {
    const res = await request(app)
      .get('/internal/feishu/auth?challenge=abc123');
    expect(res.status).toBe(200);
    expect(res.body.challenge).toBe('abc123');
  });

  it('returns stub ok when flag is off and no challenge', async () => {
    const res = await request(app).get('/internal/feishu/auth');
    expect(res.status).toBe(200);
    expect(res.body.ok).toBe(true);
    expect(res.body.mode).toBe('stub');
  });

  it('returns ok with message when flag is on', async () => {
    process.env.USE_PYTHON_AGENT = 'true';
    const res = await request(app).get('/internal/feishu/auth');
    expect(res.status).toBe(200);
    expect(res.body.ok).toBe(true);
    expect(res.body.message).toBeDefined();
  });
});
