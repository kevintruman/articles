## to create network

`docker network create worknet`


## add network to docker compose

```
services:
  app:
    image: nginx:alpine
    networks:
      - worknet

networks:
  worknet:
    external: true
```
