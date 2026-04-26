import { Body, Controller, Post } from '@nestjs/common';
import { PythonBackendClient } from '../python-backend.client';
import { BffChatRequestDto, BffSimpleChatRequestDto } from '../dto/chat.dto';

@Controller('chat')
export class BffChatController {
  constructor(private readonly pythonBackend: PythonBackendClient) {}

  @Post('simple')
  simple(@Body() body: BffSimpleChatRequestDto) {
    return this.pythonBackend.post('/api/chat/simple', body);
  }

  @Post('rag')
  rag(@Body() body: BffChatRequestDto) {
    return this.pythonBackend.post('/api/chat/rag', body);
  }

  @Post('agentic')
  agentic(@Body() body: BffChatRequestDto) {
    return this.pythonBackend.post('/api/chat/agentic', body);
  }

  @Post('query')
  query(@Body() body: BffChatRequestDto) {
    return this.pythonBackend.post('/api/chat/query', body);
  }
}
