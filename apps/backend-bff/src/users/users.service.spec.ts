import { UsersService } from './users.service';

describe('UsersService', () => {
  it('creates a lightweight profile and updates preferences', () => {
    const service = new UsersService();
    const user = { id: 'user-1', roles: ['user' as const] };

    expect(service.getOrCreate(user).preferences.streamResponses).toBe(true);

    const updated = service.updatePreferences(user, {
      locale: 'zh-CN',
      streamResponses: false,
    });

    expect(updated.preferences).toEqual(
      expect.objectContaining({
        locale: 'zh-CN',
        streamResponses: false,
      }),
    );
  });
});
