/**
 * Feature flag for gradual rollout of the Python Agent backend.
 *
 * When USE_PYTHON_AGENT=true (env var), all eligible routes delegate
 * to the Python Agent. When false (default), they return legacy no-op
 * responses so the gateway can be deployed safely before the agent
 * is production-ready.
 */

export const usePythonAgent = (): boolean =>
  process.env.USE_PYTHON_AGENT === 'true';

export const pythonAgentUrl = (): string =>
  process.env.PYTHON_AGENT_URL ?? 'http://localhost:8000';
