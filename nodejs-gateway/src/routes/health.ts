import { Router, Request, Response } from 'express';
import { createClient } from '../client';
import { usePythonAgent } from '../middleware/feature-flag';

const router = Router();

/**
 * GET /health
 *
 * Returns gateway status and, when USE_PYTHON_AGENT=true, also probes the
 * Python Agent's /health endpoint and reports its connectivity.
 */
router.get('/', async (_req: Request, res: Response): Promise<void> => {
  const base: Record<string, unknown> = {
    status: 'ok',
    gateway: 'nodejs-gateway',
    timestamp: new Date().toISOString(),
  };

  if (!usePythonAgent()) {
    res.json({ ...base, python_agent: 'disabled' });
    return;
  }

  try {
    const client = createClient();
    const agentHealth = await client.health();
    res.json({ ...base, python_agent: 'up', agent_status: agentHealth.status });
  } catch {
    res.status(502).json({ ...base, python_agent: 'down' });
  }
});

export default router;
