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
import { CasesService } from './cases.service';
import { CaseListQueryDto } from './dto/case-list-query.dto';
import { CreateCaseDto } from './dto/create-case.dto';
import { UpdateCaseDto } from './dto/update-case.dto';
import { UpdateFormDataDto } from './dto/update-form-data.dto';
import { ApplicationFilesService } from './application-files.service';

@Controller('cases')
export class CasesController {
  constructor(
    private readonly casesService: CasesService,
    private readonly applicationFilesService: ApplicationFilesService,
  ) {}

  @Post()
  create(@CurrentUserContext() user: CurrentUser, @Body() body: CreateCaseDto) {
    return this.casesService.create(user.id, body);
  }

  @Get()
  list(
    @CurrentUserContext() user: CurrentUser,
    @Query() query: CaseListQueryDto,
  ) {
    return this.casesService.list(user.id, query);
  }

  @Get(':id')
  get(@CurrentUserContext() user: CurrentUser, @Param('id') id: string) {
    return this.casesService.getForUser(user.id, id);
  }

  @Get(':id/form-data')
  getFormData(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
  ) {
    return this.casesService.getFormData(user.id, id);
  }

  @Patch(':id/form-data')
  updateFormData(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
    @Body() body: UpdateFormDataDto,
  ) {
    return this.casesService.updateFormData(
      user.id,
      id,
      body.baseApplicationRevision,
      body.values,
    );
  }

  @Patch(':id')
  update(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
    @Body() body: UpdateCaseDto,
  ) {
    return this.casesService.update(user.id, id, body);
  }

  @Delete(':id')
  async delete(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
  ) {
    await this.applicationFilesService.purgeCaseArtifacts(user.id, id);
    return this.casesService.deletePermanently(user.id, id);
  }
}
