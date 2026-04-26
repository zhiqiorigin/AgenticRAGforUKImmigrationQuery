import { Controller, Get, Query } from '@nestjs/common';
import { PythonBackendClient } from '../python-backend.client';

@Controller('import-runs')
export class BffImportRunsController {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  @Get()
  list(@Query() query: Record<string, string>) {
    return this.pythonBackend.get('/api/import-runs', query);
  }
}
