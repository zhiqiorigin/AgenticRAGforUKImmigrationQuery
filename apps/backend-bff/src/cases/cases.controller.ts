import { Body, Controller, Get, Param, Patch, Post, Query } from '@nestjs/common';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { CasesService } from './cases.service';
import { CaseListQueryDto } from './dto/case-list-query.dto';
import { CreateCaseDto } from './dto/create-case.dto';
import { UpdateCaseDto } from './dto/update-case.dto';

@Controller('cases')
export class CasesController {
  constructor(private readonly casesService: CasesService) {}

  @Post()
  create(@CurrentUserContext() user: CurrentUser, @Body() body: CreateCaseDto) {
    return this.casesService.create(user.id, body);
  }

  @Get()
  list(@CurrentUserContext() user: CurrentUser, @Query() query: CaseListQueryDto) {
    return this.casesService.list(user.id, query);
  }

  @Get(':id')
  get(@CurrentUserContext() user: CurrentUser, @Param('id') id: string) {
    return this.casesService.getForUser(user.id, id);
  }

  @Patch(':id')
  update(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
    @Body() body: UpdateCaseDto,
  ) {
    return this.casesService.update(user.id, id, body);
  }
}
