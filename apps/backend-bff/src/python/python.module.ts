import { Module } from '@nestjs/common';
import { PythonAgentClient } from './python-agent.client';
import { PythonBackendClient } from './python-backend.client';

@Module({
  providers: [PythonBackendClient, PythonAgentClient],
  exports: [PythonBackendClient, PythonAgentClient],
})
export class PythonModule {}
