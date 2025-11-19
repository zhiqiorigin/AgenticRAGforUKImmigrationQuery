import {
  Controller,
  Get,
  Post,
  Put,
  Delete,
  Body,
  Param,
  UseGuards,
  UseInterceptors,
  HttpException,
  HttpStatus,
} from '@nestjs/common';
import { UsersService } from './users.service';
import { CreateUserDto, UpdateUserDto } from './dto/user.dto';
import { RateLimitGuard } from '../../common/guards';
import { LoggingInterceptor } from '../../common/interceptors';
import { RequestId, CurrentUser } from '../../common/decorators';

@Controller('api/users')
@UseGuards(RateLimitGuard)
@UseInterceptors(LoggingInterceptor)
export class UsersController {
  constructor(private readonly usersService: UsersService) {}

  /**
   * 创建用户
   */
  @Post()
  async create(
    @Body() createUserDto: CreateUserDto,
    @RequestId() requestId: string,
  ) {
    // 检查用户名是否已存在
    const usernameTaken = await this.usersService.isUsernameTaken(
      createUserDto.username,
    );
    if (usernameTaken) {
      throw new HttpException(
        'Username already taken',
        HttpStatus.BAD_REQUEST,
      );
    }

    // 检查邮箱是否已存在
    const emailTaken = await this.usersService.isEmailTaken(
      createUserDto.email,
    );
    if (emailTaken) {
      throw new HttpException('Email already registered', HttpStatus.BAD_REQUEST);
    }

    return await this.usersService.create(createUserDto);
  }

  /**
   * 获取所有用户
   */
  @Get()
  async findAll(@RequestId() requestId: string) {
    return await this.usersService.findAll();
  }

  /**
   * 获取单个用户
   */
  @Get(':id')
  async findById(@Param('id') id: string, @RequestId() requestId: string) {
    const user = await this.usersService.findById(id);
    
    if (!user) {
      throw new HttpException('User not found', HttpStatus.NOT_FOUND);
    }

    return user;
  }

  /**
   * 更新用户
   */
  @Put(':id')
  async update(
    @Param('id') id: string,
    @Body() updateUserDto: UpdateUserDto,
    @RequestId() requestId: string,
    @CurrentUser() currentUser: any,
  ) {
    // TODO: 添加权限检查 - 只允许用户更新自己的信息或管理员更新任何用户
    if (currentUser?.id !== id && currentUser?.role !== 'admin') {
      throw new HttpException(
        'Forbidden',
        HttpStatus.FORBIDDEN,
      );
    }

    return await this.usersService.update(id, updateUserDto);
  }

  /**
   * 删除用户
   */
  @Delete(':id')
  async delete(
    @Param('id') id: string,
    @RequestId() requestId: string,
    @CurrentUser() currentUser: any,
  ) {
    // TODO: 添加权限检查 - 只允许管理员删除
    if (currentUser?.role !== 'admin') {
      throw new HttpException('Forbidden', HttpStatus.FORBIDDEN);
    }

    await this.usersService.delete(id);
    return { message: 'User deleted successfully' };
  }
}
