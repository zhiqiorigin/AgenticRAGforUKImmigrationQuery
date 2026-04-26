import { Body, Controller, Get, Post, Query } from '@nestjs/common';
import { PythonBackendClient } from '../python-backend.client';

@Controller('knowledge-base')
export class BffKnowledgeBaseController {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  @Get()
  list(@Query() query: Record<string, string>) {
    return this.pythonBackend.get('/api/knowledge-base', query);
  }

  @Post()
  create(@Body() body: unknown) {
    return this.pythonBackend.post('/api/knowledge-base', body);
  }

  @Post('default')
  createDefault() {
    return this.pythonBackend.post('/api/knowledge-base/default');
  }
}
