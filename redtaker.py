import math, random
import argparse
from pathlib import Path
from redgifs import API, errors
from tqdm import tqdm

def parse_args(argv=None):
    p = argparse.ArgumentParser()

    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--query")
    group.add_argument("--creator")

    p.add_argument("--count", type=int, default=69)
    p.add_argument("--path", type=Path, default=Path("."))

    args = p.parse_args(argv)

    return args

def main(argv=None):
    args = parse_args(argv)

    api = API()
    api.login()

    actual_count = 0
    result_count = 80

    if args.creator:
        tqdm.write(f"RedTAKER - Trying to download {args.count} RedGIFs clips for creator \"{args.creator}\" to path \"{args.path}\"")
    else:
        tqdm.write(f"RedTAKER - Trying to download {args.count} RedGIFs clips for query \"{args.query}\" to path \"{args.path}\"")

    pbar = tqdm(total=args.count, desc=f"RedTAKER - Downloading RedGIFs", unit="clip")

    try:
        try:
            if args.creator:
                pagingResult = api.search_creator(args.creator, count=1)
            else:
                pagingResult = api.search(args.query, count=1)

            total = pagingResult.total
            max_pages = min(math.ceil(total / result_count), 12)

            max_retries = 1000
            retry_count = 0

            while actual_count < args.count:
                retry_count += 1
                if retry_count > max_retries:
                    tqdm.write(f"RedTAKER - Reached maximum retry limit ({max_retries}). Stopping download early.")
                    pbar.close()
                    break

                random_page = random.randint(1, max_pages)

                if args.creator:
                    result = api.search_creator(args.creator, count=result_count, page=random_page)
                else:
                    result = api.search(args.query, count=result_count, page=random_page)

                if result.gifs is None:
                    tqdm.write(f'RedTAKER - No results found for {result.searched_for}')
                    pbar.close()
                    break

                if result.gifs:
                    random_gif = random.choice(result.gifs)
                    video_url = random_gif.urls.hd
                    file_path = args.path / f"{random_gif.id}.mp4"

                    if file_path.exists():
                        continue

                    api.download(video_url, str(file_path))
                    actual_count += 1

                pbar.update(1)
                retry_count = 0
        except errors.HTTPException as he:
            pbar.close()
            if he.status == 429:
                tqdm.write(f"RedTAKER - Rate limit hit when downloading")
            else:
                tqdm.write(f"RedTAKER - HTTP error during download: {he}")
        except KeyboardInterrupt:
            pbar.close()
            tqdm.write("\nRedTAKER - Cancelled by user (Ctrl-C).")
        except Exception as e:
            pbar.close()
            tqdm.write(f"RedTAKER - Error during download: {e}")
    finally:
        api.close()
        pbar.close()
        tqdm.write(f"RedTAKER - Downloaded {actual_count} RedGIFs")

if __name__ == "__main__":
    main()