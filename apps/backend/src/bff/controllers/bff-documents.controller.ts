import {
  Controller,
  Get,
  Param,
  Query,
} from '@nestjs/common';
import { PythonBackendClient } from '../python-backend.client';

@Controller('documents')
export class BffDocumentsController {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  @Get()
  list(@Query() query: Record<string, string>) {
    return this.pythonBackend.get('/api/documents', query);
  }

  @Get(':id')
  get(@Param('id') id: string) {
    return this.pythonBackend.get(`/api/documents/${id}`);
  }

}
