/**
 * /internal/feishu/* stub routes.
 *
 * When USE_PYTHON_AGENT=false (default): return minimal no-op responses so
 * Feishu webhook delivery succeeds without errors.
 *
 * When USE_PYTHON_AGENT=true: delegate to the Python Agent for real processing.
 *
 * Three endpoints:
 *   POST /internal/feishu/message      — incoming chat messages
 *   POST /internal/feishu/interactive  — card interactive callbacks
 *   GET  /internal/feishu/auth         — OAuth challenge / URL verification
 */

import { Router, Request, Response } from 'express';
import { createClient } from '../client';
import { usePythonAgent } from '../middleware/feature-flag';

const router = Router();

// ---------------------------------------------------------------------------
// POST /internal/feishu/message
// ---------------------------------------------------------------------------
router.post('/message', async (req: Request, res: Response): Promise<void> => {
  if (!usePythonAgent()) {
    res.json({ ok: true, mode: 'stub', message: 'message received (no-op)' });
    return;
  }
  try {
    const client = createClient();
    const result = await client.routing({
      jd_text: req.body?.content ?? '',
      resume_text: req.body?.resume ?? '',
    });
    res.json({ ok: true, routing: result });
  } catch (err) {
    res.status(502).json({ ok: false, error: String(err) });
  }
});

// ---------------------------------------------------------------------------
// POST /internal/feishu/interactive
// ---------------------------------------------------------------------------
router.post('/interactive', async (req: Request, res: Response): Promise<void> => {
  if (!usePythonAgent()) {
    res.json({ ok: true, mode: 'stub', message: 'interactive callback received (no-op)' });
    return;
  }
  try {
    const client = createClient();
    const result = await client.labelJd({
      jd_text: req.body?.jd_text ?? '',
    });
    res.json({ ok: true, label: result });
  } catch (err) {
    res.status(502).json({ ok: false, error: String(err) });
  }
});

// ---------------------------------------------------------------------------
// GET /internal/feishu/auth
// ---------------------------------------------------------------------------
router.get('/auth', (req: Request, res: Response): void => {
  const challenge = req.query['challenge'];
  if (challenge) {
    res.json({ challenge });
    return;
  }
  if (!usePythonAgent()) {
    res.json({ ok: true, mode: 'stub', message: 'auth endpoint ready' });
    return;
  }
  res.json({ ok: true, message: 'auth endpoint ready' });
});

export default router;
