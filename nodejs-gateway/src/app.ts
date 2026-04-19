import 'dotenv/config';
import express from 'express';
import healthRouter from './routes/health';
import feishuRouter from './routes/feishu';

export function createApp(): express.Application {
  const app = express();
  app.use(express.json());

  app.use('/health', healthRouter);
  app.use('/internal/feishu', feishuRouter);

  return app;
}

/* istanbul ignore next */
if (require.main === module) {
  const app = createApp();
  const port = Number(process.env.PORT ?? 3000);
  app.listen(port, () => {
    console.log(`nodejs-gateway listening on port ${port}`);
    console.log(`USE_PYTHON_AGENT=${process.env.USE_PYTHON_AGENT ?? 'false'}`);
  });
}
