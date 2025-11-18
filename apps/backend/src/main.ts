import { NestFactory } from '@nestjs/core';
import { AppModule } from './app.module';
import { add } from "@memora/utils";


async function bootstrap() {
  console.log(add(1, 2));
  const app = await NestFactory.create(AppModule);
  await app.listen(process.env.PORT ?? 3000);
}
bootstrap();
