import { Injectable } from '@nestjs/common';
import { CurrentUser } from '../auth/types/current-user.type';
import { UpdateUserPreferencesDto } from './dto/update-user-preferences.dto';
import { UserProfile } from './entities/user.entity';

@Injectable()
export class UsersService {
  private readonly users = new Map<string, UserProfile>();

  getOrCreate(currentUser: CurrentUser): UserProfile {
    const existing = this.users.get(currentUser.id);
    if (existing) {
      return { ...existing };
    }

    const now = new Date().toISOString();
    const profile: UserProfile = {
      ...currentUser,
      preferences: {
        streamResponses: true,
      },
      createdAt: now,
      updatedAt: now,
    };
    this.users.set(profile.id, profile);
    return { ...profile };
  }

  updatePreferences(
    currentUser: CurrentUser,
    input: UpdateUserPreferencesDto,
  ): UserProfile {
    const existing = this.getOrCreate(currentUser);
    const updated: UserProfile = {
      ...existing,
      preferences: {
        ...existing.preferences,
        ...input,
      },
      updatedAt: new Date().toISOString(),
    };

    this.users.set(currentUser.id, updated);
    return { ...updated };
  }
}
