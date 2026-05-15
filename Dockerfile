FROM ghcr.io/prefix-dev/pixi:0.41.4 AS build

WORKDIR /app
COPY . .
RUN pixi install
RUN pixi run install-frontend
RUN pixi run build-frontend

FROM ghcr.io/prefix-dev/pixi:0.41.4

WORKDIR /app
COPY --from=build /app /app

ENV HOST=0.0.0.0 \
    PORT=8000 \
    MPLBACKEND=Agg

EXPOSE 8000
CMD ["pixi", "run", "serve"]
