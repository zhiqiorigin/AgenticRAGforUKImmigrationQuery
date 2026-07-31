import 'reflect-metadata';
import { ConfigModule } from '@nestjs/config';
import { DataSource } from 'typeorm';
import { databaseOptions } from './typeorm.options';

ConfigModule.forRoot({ envFilePath: '.env' });

export default new DataSource(databaseOptions((key) => process.env[key]));
