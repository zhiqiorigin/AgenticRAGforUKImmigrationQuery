import {
  Body,
  Controller,
  Delete,
  Get,
  Param,
  Patch,
  Post,
  Query,
} from '@nestjs/common';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ConversationsService } from './conversations.service';
import { CreateConversationDto } from './dto/create-conversation.dto';
import { ConversationListQueryDto } from './dto/conversation-list-query.dto';
import { UpdateConversationDto } from './dto/update-conversation.dto';
import { CasesService } from '../cases/cases.service';
import { ReorderConversationsDto } from './dto/reorder-conversations.dto';

@Controller('conversations')
export class ConversationsController {
  constructor(
    private readonly conversationsService: ConversationsService,
    private readonly casesService: CasesService,
  ) {}

  @Post()
  async create(
    @Body() body: CreateConversationDto,
    @CurrentUserContext() user: CurrentUser,
  ) {
    if (body.caseId) {
      await this.casesService.getForUser(user.id, body.caseId);
    }
    return this.conversationsService.create(body, user.id);
  }

  @Get()
  list(
    @Query() query: ConversationListQueryDto,
    @CurrentUserContext() user: CurrentUser,
  ) {
    return this.conversationsService.list(query, user.id);
  }

  @Patch('order')
  reorder(
    @Body() body: ReorderConversationsDto,
    @CurrentUserContext() user: CurrentUser,
  ) {
    return this.conversationsService.reorder(body, user.id);
  }

  @Get(':id')
  get(@Param('id') id: string, @CurrentUserContext() user: CurrentUser) {
    return this.conversationsService.get(id, user.id);
  }

  @Get(':id/messages')
  getMessages(
    @Param('id') id: string,
    @CurrentUserContext() user: CurrentUser,
  ) {
    return this.conversationsService.getMessages(id, user.id);
  }

  @Patch(':id')
  update(
    @Param('id') id: string,
    @Body() body: UpdateConversationDto,
    @CurrentUserContext() user: CurrentUser,
  ) {
    return this.conversationsService.update(id, body, user.id);
  }

  @Delete(':id')
  delete(@Param('id') id: string, @CurrentUserContext() user: CurrentUser) {
    return this.conversationsService.delete(id, user.id);
  }
}
