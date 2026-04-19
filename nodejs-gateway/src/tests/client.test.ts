/**
 * Unit tests for PythonAgentClient and feature-flag middleware.
 * Uses axios-mock-adapter to intercept HTTP calls — no real network required.
 */

import axios from 'axios';
import MockAdapter from 'axios-mock-adapter';
import { PythonAgentClient, createClient } from '../client';
import { usePythonAgent, pythonAgentUrl } from '../middleware/feature-flag';

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function makeClient(mock: MockAdapter): PythonAgentClient {
  const client = new PythonAgentClient('http://mock-agent');
  // Inject mock into the internal axios instance via the baseURL check
  return client;
}

// We'll create a fresh client backed by a mocked axios instance per test.
let mock: MockAdapter;

beforeEach(() => {
  // Mount the mock on the *default* axios instance (the one our client uses internally)
  mock = new MockAdapter(axios);
});

afterEach(() => {
  mock.restore();
  delete process.env.USE_PYTHON_AGENT;
  delete process.env.PYTHON_AGENT_URL;
});

// ---------------------------------------------------------------------------
// Feature flag
// ---------------------------------------------------------------------------

describe('usePythonAgent()', () => {
  it('returns false when env var is absent', () => {
    expect(usePythonAgent()).toBe(false);
  });

  it('returns false when env var is "false"', () => {
    process.env.USE_PYTHON_AGENT = 'false';
    expect(usePythonAgent()).toBe(false);
  });

  it('returns true when env var is "true"', () => {
    process.env.USE_PYTHON_AGENT = 'true';
    expect(usePythonAgent()).toBe(true);
  });
});

describe('pythonAgentUrl()', () => {
  it('returns default URL when env var is absent', () => {
    expect(pythonAgentUrl()).toBe('http://localhost:8000');
  });

  it('returns env var value when set', () => {
    process.env.PYTHON_AGENT_URL = 'http://my-agent:9000';
    expect(pythonAgentUrl()).toBe('http://my-agent:9000');
  });
});

describe('createClient()', () => {
  it('returns a PythonAgentClient instance', () => {
    const c = createClient('http://test:8000');
    expect(c).toBeInstanceOf(PythonAgentClient);
  });
});

// ---------------------------------------------------------------------------
// PythonAgentClient.health()
// ---------------------------------------------------------------------------

describe('PythonAgentClient.health()', () => {
  it('returns HealthResponse on 200', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onGet('http://mock-agent/health').reply(200, { status: 'ok', version: '1.0.0' });
    const result = await client.health();
    expect(result.status).toBe('ok');
    expect(result.version).toBe('1.0.0');
  });

  it('throws on 500', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onGet('http://mock-agent/health').reply(500);
    await expect(client.health()).rejects.toThrow();
  });

  it('throws on network error', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onGet('http://mock-agent/health').networkError();
    await expect(client.health()).rejects.toThrow();
  });
});

// ---------------------------------------------------------------------------
// PythonAgentClient.labelJd()
// ---------------------------------------------------------------------------

describe('PythonAgentClient.labelJd()', () => {
  const mockLabel = {
    job_type: 'tech',
    sub_type: 'frontend',
    level: 'senior',
    locale: 'zh',
    channel: 'social',
    reasoning: '前端岗+5年',
    confidence: 0.85,
  };

  it('returns JdLabelResponse on success', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/jd/label').reply(200, mockLabel);
    const result = await client.labelJd({ jd_text: '高级前端工程师' });
    expect(result.job_type).toBe('tech');
    expect(result.confidence).toBe(0.85);
  });

  it('sends jd_text in request body', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/jd/label', { jd_text: '测试JD' }).reply(200, mockLabel);
    const result = await client.labelJd({ jd_text: '测试JD' });
    expect(result.job_type).toBe('tech');
  });

  it('throws on 422 validation error', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/jd/label').reply(422, { detail: 'invalid' });
    await expect(client.labelJd({ jd_text: '' })).rejects.toThrow();
  });

  it('throws on timeout', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/jd/label').timeout();
    await expect(client.labelJd({ jd_text: 'test' })).rejects.toThrow();
  });
});

// ---------------------------------------------------------------------------
// PythonAgentClient.analyzeResume()
// ---------------------------------------------------------------------------

describe('PythonAgentClient.analyzeResume()', () => {
  const mockResume = {
    skills: ['Python', 'React'],
    experience_years: 3,
    education_level: 'bachelor',
    language: 'zh',
  };

  it('returns ResumeAnalyzeResponse on success', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/resume/analyze').reply(200, mockResume);
    const result = await client.analyzeResume({ resume_text: '3年Python经验' });
    expect(result.skills).toContain('Python');
    expect(result.experience_years).toBe(3);
  });

  it('throws on 500', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/resume/analyze').reply(500);
    await expect(client.analyzeResume({ resume_text: 'test' })).rejects.toThrow();
  });
});

// ---------------------------------------------------------------------------
// PythonAgentClient.routing()
// ---------------------------------------------------------------------------

describe('PythonAgentClient.routing()', () => {
  const mockRouting = {
    job_type: 'ops',
    sub_type: 'bd',
    level: 'middle',
    locale: 'en',
    channel: 'social',
    expected_skills: ['interview_rag'],
    forbidden_skills: ['github_scan', 'portfolio_check'],
    confidence: 0.75,
  };

  it('returns RoutingResponse on success', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/routing/decide').reply(200, mockRouting);
    const result = await client.routing({ jd_text: 'BD Manager', resume_text: 'sales background' });
    expect(result.job_type).toBe('ops');
    expect(result.expected_skills).toContain('interview_rag');
  });

  it('works without resume_text', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/routing/decide').reply(200, mockRouting);
    const result = await client.routing({ jd_text: 'BD Manager' });
    expect(result.confidence).toBe(0.75);
  });

  it('throws on network error', async () => {
    const client = new PythonAgentClient('http://mock-agent');
    mock.onPost('http://mock-agent/routing/decide').networkError();
    await expect(client.routing({ jd_text: 'test' })).rejects.toThrow();
  });
});
