import { NotFoundException } from '@nestjs/common';
import { CasesService } from '../cases/cases.service';
import { ConversationsController } from './conversations.controller';
import { ConversationsService } from './conversations.service';

describe('ConversationsController', () => {
  const user = { id: 'user-1', roles: ['user' as const] };
  let cases: CasesService;
  let conversations: ConversationsService;
  let controller: ConversationsController;

  beforeEach(() => {
    cases = new CasesService();
    conversations = new ConversationsService();
    controller = new ConversationsController(conversations, cases);
  });

  it('creates a conversation bound to a user-owned case', async () => {
    const visaCase = await cases.create(user.id, { route: 'Student' });

    const conversation = await controller.create({ caseId: visaCase.id }, user);

    expect(conversation.caseId).toBe(visaCase.id);
    expect(conversation.userId).toBe(user.id);
  });

  it('rejects a case owned by another user', async () => {
    const visaCase = await cases.create('user-2', { route: 'Family' });

    await expect(
      controller.create({ caseId: visaCase.id }, user),
    ).rejects.toThrow(NotFoundException);
    expect((await conversations.list({}, user.id)).items).toHaveLength(0);
  });
});
