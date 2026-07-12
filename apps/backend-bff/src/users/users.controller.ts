import { Body, Controller, Get, Patch } from '@nestjs/common';
import { CurrentUserContext } from '../auth/decorators/current-user.decorator';
import type { CurrentUser } from '../auth/types/current-user.type';
import { UpdateUserPreferencesDto } from './dto/update-user-preferences.dto';
import { UsersService } from './users.service';

@Controller('users')
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  @Get('me')
  me(@CurrentUserContext() user: CurrentUser) {
    return this.usersService.getOrCreate(user);
  }

  @Patch('me/preferences')
  updatePreferences(
    @CurrentUserContext() user: CurrentUser,
    @Body() body: UpdateUserPreferencesDto,
  ) {
    return this.usersService.updatePreferences(user, body);
  }
}
