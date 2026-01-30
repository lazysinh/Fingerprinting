import asyncio
import logging
from datetime import datetime
from colorama import init, Fore, Style
from camoufox.async_api import AsyncCamoufox
from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from camoufox import DefaultAddons
from urllib.parse import urlparse
import warnings
from camoufox.warnings import LeakWarning

warnings.filterwarnings("ignore", category=LeakWarning)

init(autoreset=True)

timestamp = lambda: datetime.now().strftime("%H:%M:%S")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

BROWSERSCAN_URL = "https://browserscan.net"

def read_proxies(file_path="proxy.txt"):
    proxies = []
    with open(file_path, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                parts = line.split(":")
                if len(parts) == 2:
                    ip, port = parts
                    proxies.append({"server": f"socks5://{ip}:{port}"})
                elif len(parts) == 4:
                    ip, port, user, pwd = parts
                    proxies.append({
                        "server": f"http://{ip}:{port}",
                        "username": user,
                        "password": pwd
                    })
    return proxies

async def check_authenticity(proxy=None):
    ip = None
    if proxy:
        server = proxy.get("server", "")
        if server:
            parsed = urlparse(server)
            ip = parsed.hostname

    config = {}
    if ip:
        config['webrtc:ipv4'] = ip # because geoip is false webrtc gotta be done like this

    try:
        async with AsyncCamoufox(
            headless=False,
            humanize=True,
            config=config,
            proxy=proxy,
            os="linux",
            exclude_addons=[DefaultAddons.UBO]
        ) as browser:
            context = await browser.new_context(timezone_id="America/Los_Angeles") #  should make your own geoip=true since it fails to do timezones sometimes for me
            page = await context.new_page()

            await page.goto(BROWSERSCAN_URL, timeout=30000)
            await page.wait_for_load_state("networkidle", timeout=30000)

            authenticity_element = await page.wait_for_selector('._1xif59g > span:nth-child(2)', timeout=15000)
            authenticity_text = (await authenticity_element.text_content()).strip()

            if "100%" in authenticity_text:
                print(f"{Fore.LIGHTBLACK_EX}[ {Style.BRIGHT}{Fore.GREEN}SUCCESS {Fore.LIGHTBLACK_EX} │ {timestamp()} ] Authenticity=[{Style.BRIGHT}{Fore.GREEN}{authenticity_text}{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL}")
            else:
                print(f"{Fore.LIGHTBLACK_EX}[ {Style.BRIGHT}{Fore.RED}WARNING {Fore.LIGHTBLACK_EX} │ {timestamp()} ] Authenticity=[{Style.BRIGHT}{Fore.RED}{authenticity_text}{Fore.LIGHTBLACK_EX}]{Style.RESET_ALL}")

            await page.close()

    except PlaywrightTimeoutError:
        logging.error("Playwright timeout occurred.")
    except Exception as e:
        logging.exception(f"Unexpected error: {str(e)}")

async def main():
    proxies = read_proxies("proxy.txt")
    for proxy in proxies:
        await check_authenticity(proxy)

if __name__ == "__main__":
    asyncio.run(main())
