import {
  Body,
  Controller,
  Get,
  Param,
  Patch,
  Post,
  Query,
} from '@nestjs/common';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { ApplicationProposalsService } from './application-proposals.service';
import {
  ApplyApplicationProposalDto,
  DecideApplicationProposalChangeDto,
} from './dto/application-proposal.dto';

@Controller('application-proposals')
export class ApplicationProposalsController {
  constructor(private readonly proposals: ApplicationProposalsService) {}

  @Get()
  list(
    @CurrentUserContext() user: CurrentUser,
    @Query('caseId') caseId?: string,
  ) {
    return this.proposals.list(user.id, caseId);
  }

  @Get(':id')
  get(@CurrentUserContext() user: CurrentUser, @Param('id') id: string) {
    return this.proposals.get(user.id, id);
  }

  @Patch(':id/changes/:changeId')
  decide(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
    @Param('changeId') changeId: string,
    @Body() body: DecideApplicationProposalChangeDto,
  ) {
    return this.proposals.decide(
      user.id,
      id,
      changeId,
      body.decision,
      body.editedValue,
    );
  }

  @Post(':id/reject')
  reject(@CurrentUserContext() user: CurrentUser, @Param('id') id: string) {
    return this.proposals.reject(user.id, id);
  }

  @Post(':id/apply')
  apply(
    @CurrentUserContext() user: CurrentUser,
    @Param('id') id: string,
    @Body() body: ApplyApplicationProposalDto,
  ) {
    return this.proposals.apply(user.id, id, body.idempotencyKey);
  }
}
