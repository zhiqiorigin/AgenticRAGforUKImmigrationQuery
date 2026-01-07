import { Controller, Get, Post, Body, Param, Patch, Delete, Logger } from '@nestjs/common';
import { KnowledgeBaseService } from './knowledgeBase.service';
import { KnowledgeBaseEntity } from './knowledgeBase.entity';
import { CreateKnowledgeBaseDto } from './dto/create-knowledgebase.dto';
import { UpdateKnowledgeBaseDto } from './dto/update-knowledgebase.dto';
import { IdParamDto } from '../../common/dto';

@Controller('knowledgebases')
export class KnowledgeBaseController {
  private readonly logger = new Logger(KnowledgeBaseController.name);

  constructor(private readonly knowledgeBaseService: KnowledgeBaseService) {}

  @Post()
  async create(@Body() dto: CreateKnowledgeBaseDto): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.create({ ...dto, ownerId: 'system_admin' });
  }

  @Get()
  async findAll(): Promise<KnowledgeBaseEntity[]> {
    return this.knowledgeBaseService.findAll();
  }

  @Get(':id')
  async findOne(@Param() params: IdParamDto): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.findOne(params.id);
  }

  @Patch(':id')
  async update(
    @Param() params: IdParamDto,
    @Body() dto: UpdateKnowledgeBaseDto,
  ): Promise<KnowledgeBaseEntity> {
    return this.knowledgeBaseService.update(params.id, dto);
  }

  @Delete(':id')
  async remove(@Param() params: IdParamDto): Promise<void> {
    return this.knowledgeBaseService.remove(params.id);
  }
}