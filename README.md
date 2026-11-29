[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/P5P2TUSN3)

🇵🇸
# Stremio Jackett Addon

Elevate your Stremio experience with seamless access to Jackett torrent links, effortlessly fetching torrents for your
selected movies within the Stremio interface.

# Disclaimer

I am not responsible for any content downloaded through this addon.

# Support on Discord [here](https://discord.gg/7yZ5PzaPYb)

# Prerequisites

- A [Jackett](https://github.com/Jackett/Jackett) server reachable from the add-on.
- Python 3.11+ and pip.
- *(optionnal)* A Real-Debrid, All-Debrid, Premiumize or TorBox account.
- AniList can be used for anime metadata without an API key.

AniList IDs are accepted with their provider prefix, for example
`anilist:12345:1:12` for a series episode and `anilist:12345` for a movie.
The `anime` stream type is also supported and resolves to a movie or series
based on AniList's media format.

# Installation

## If you are a newbie, check the [wiki](https://github.com/aymene69/stremio-jackett/wiki)

## Without Docker

- On your computer, clone the repository
    ```sh
    git clone https://github.com/Akar1881/stremio-jackett.git
    cd stremio-jackett/source
    ```
- Once done, install dependencies
    ```sh
    python -m pip install -r requirements.txt
    ````
- Now just run your addon, access the link and add it to your Stremio app!
    ```sh
    python3 -m uvicorn main:app --reload --port YOUR_PORT
    ````
  And access it via `your_ip:YOUR_PORT`

## With Docker

- Build the image from this checkout, then start the container
    ```sh
    docker build -t stremio-jackett:local ./source
    docker run --name stremio-jackett -p 3000:3000 -d stremio-jackett:local
    ```
  And access it via `your_ip:3000`

    - To update your container, rebuild the local image and recreate it:

      ```sh
      docker build -t stremio-jackett:local ./source
      docker stop stremio-jackett
      docker rm stremio-jackett
      docker run --name stremio-jackett -p 3000:3000 -d stremio-jackett:local
      ```

## With Docker Compose (local build)

- From the repository root, build and start the add-on locally. Compose builds from `source/` and does not need a published image:

  ```sh
  docker compose -f deployment/docker-compose.yml up --build -d
  ```

- This starts only the add-on; it does not install Jackett or FlareSolverr. The host port defaults to `3000` and can be changed with `ADDON_PORT`.
- If Jackett and FlareSolverr are already running in Docker on this host, and their ports are bound to `127.0.0.1`, create a shared Docker network and attach the three containers. This lets the add-on reach Jackett without exposing its port publicly:

  ```sh
  docker network create stremio-search
  docker network connect --alias jackett stremio-search jackett
  docker network connect --alias flaresolverr stremio-search flaresolverr
  docker network connect stremio-search stremio-jackett-local
  ```

  Configure Jackett in the add-on as `http://jackett:9117`. Keep FlareSolverr configured inside Jackett as it is now. If Jackett runs directly on the host instead, use `http://host.docker.internal:<JACKETT_PORT>` only when Jackett listens on a host interface reachable from Docker.
- To also run the bundled Jackett and FlareSolverr containers, opt in to the `bundled-search` profile:

  ```sh
  docker compose --profile bundled-search -f deployment/docker-compose.yml up --build -d
  ```

  Their host ports default to `9117` and `8191`; override them with `JACKETT_PORT` and `FLARESOLVERR_PORT`. When using the bundled services, configure Jackett in the add-on with `http://jackett:9117` and FlareSolverr inside Jackett with `http://flaresolverr:8191`.
- Stop the stack with:

  ```sh
  docker compose -f deployment/docker-compose.yml down
  ```

I recommend also deploying Nginx Proxy Manager and securing your network with SSL.
If you need to have a different root path, you can pass the `ROOT_PATH` environment variable to the app.

## Optional Configuration with environment variables

| Variable                      | Description                                    | Default |
|-------------------------------|------------------------------------------------|---------|
| `ROOT_PATH`                   | The root path of your addon                    | `/`     |
| `DISABLE_JACKETT_IMDB_SEARCH` | If you want to disable the Jackett IMDB search | `False` |

## Thanks to [elfhosted.com](https://elfhosted.com) for hosting the cache server!
