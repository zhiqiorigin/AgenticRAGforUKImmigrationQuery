import { Body, Controller, Get, Param, Patch, Post, Query } from '@nestjs/common';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ConversationsService } from './conversations.service';
import { CreateConversationDto } from './dto/create-conversation.dto';
import { ConversationListQueryDto } from './dto/conversation-list-query.dto';
import { UpdateConversationDto } from './dto/update-conversation.dto';

@Controller('conversations')
export class ConversationsController {
  constructor(private readonly conversationsService: ConversationsService) {}

  @Post()
  create(@Body() body: CreateConversationDto, @CurrentUserContext() user: CurrentUser) {
    return this.conversationsService.create(body, user.id);
  }

  @Get()
  list(@Query() query: ConversationListQueryDto, @CurrentUserContext() user: CurrentUser) {
    return this.conversationsService.list(query, user.id);
  }

  @Get(':id')
  get(@Param('id') id: string) {
    return this.conversationsService.get(id);
  }

  @Get(':id/messages')
  getMessages(@Param('id') id: string) {
    return this.conversationsService.getMessages(id);
  }

  @Patch(':id')
  update(@Param('id') id: string, @Body() body: UpdateConversationDto) {
    return this.conversationsService.update(id, body);
  }
}
