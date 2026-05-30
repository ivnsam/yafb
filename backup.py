from pathlib import Path
from playwright.sync_api import sync_playwright

PROJECT_URL = "https://www.figma.com/files/team/123444567898856770/project/10101234"


def main():

    DOWNLOAD_DIR = Path("downloads")
    DOWNLOAD_DIR.mkdir(exist_ok=True)

    with sync_playwright() as p:

        browser = p.chromium.launch(
            channel="chrome",
            headless=False
        )

        context = browser.new_context(
            accept_downloads=True,
        )

        page = context.new_page()

        print("\n===================================")
        print("STEP 1")
        print("Login to Figma manually")
        print("Then type OK here")
        print("===================================\n")

        page.goto("https://www.figma.com/login")

        input("> ")

        print("\nOpening project...\n")

        page.goto(
            PROJECT_URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        print("Waiting for Figma UI...\n")

        page.wait_for_timeout(10000)

        page.mouse.wheel(0, 3000)

        page.wait_for_timeout(3000)

        print("Searching file cards...\n")

        buttons = page.locator(
            'button[data-card-main-action="true"][class*="card-primitive__button__"]:visible'
        )

        count = buttons.count()

        print(f"Buttons found: {count}\n")

        valid_buttons = []

        for i in range(count):

            btn = buttons.nth(i)

            box = btn.bounding_box()

            print(f"Button #{i}")
            print(box)

            if not box:
                continue

            # фильтруем только большие карточки файлов
            if box["width"] > 200 and box["height"] > 150:
                valid_buttons.append(i)

        print("\nValid file cards:\n")

        for idx in valid_buttons:
            print(f"Card index: {idx}")

        if not valid_buttons:
            print("\nNo valid file cards found.")
            input("> ")
            browser.close()
            return

        print("\nOpening all files in new tabs...\n")

        for idx in valid_buttons:

            print(f"\nProcessing card #{idx}")

            btn = buttons.nth(idx)

            # right click
            btn.click(button="right")

            page.wait_for_timeout(1000)

            # open in new tab
            page.locator(
                '[data-testid="dropdown-option-Open in new tab"]'
            ).click()

            print("Opened in new tab")

            page.wait_for_timeout(3000)

        print("\nCollecting opened tabs...\n")

        opened_pages = []

        for pge in context.pages:

            if pge == page:
                continue

            opened_pages.append(pge)

            print(pge.url)

        print("\nProcessing opened files...\n")

        for i, file_page in enumerate(opened_pages, start=1):

            print(f"\n========== FILE {i} ==========\n")

            file_page.bring_to_front()

            print("Waiting for file loader to disappear...")

            try:

                file_page.wait_for_selector(
                    'div[class*="progress_bar--outer"]',
                    state="detached",
                    timeout=120000
                )

            except Exception as e:

                print("Loader wait skipped:")
                print(e)

            file_page.wait_for_timeout(3000)

            print("Waiting for main menu...")

            file_page.wait_for_selector(
                'button[aria-label="Main menu"]',
                timeout=120000
            )

            file_page.wait_for_timeout(2000)

            print("Opening main menu...")

            main_menu = file_page.locator(
                'button[aria-label="Main menu"]:visible'
            ).first

            main_menu.click()

            file_page.wait_for_timeout(2000)

            print("Clicking File...")

            file_page.get_by_role(
                "menuitem",
                name="File",
                exact=True
            ).click(timeout=30000)

            file_page.wait_for_timeout(2000)

            print("Clicking Save local copy...")

            save_btn = file_page.locator(
                'li[role="menuitem"]'
            ).filter(
                has_text="Save local copy"
            ).first

            save_btn.wait_for(timeout=30000)

            with file_page.expect_download(timeout=120000) as download_info:

                save_btn.click()

            download = download_info.value

            filename = download.suggested_filename

            save_path = unique_path(
                DOWNLOAD_DIR,
                filename
            )

            download.save_as(str(save_path))

            print(f"Saved: {save_path}")

            file_page.wait_for_timeout(5000)

        print("\n===================================")
        print("DONE")
        print("Type OK to exit")
        print("===================================\n")

        input("> ")

        browser.close()


def unique_path(directory: Path, filename: str) -> Path:

    path = directory / filename

    if not path.exists():
        return path

    stem = path.stem
    suffix = path.suffix

    counter = 1

    while True:

        candidate = directory / f"{stem} ({counter}){suffix}"

        if not candidate.exists():
            return candidate

        counter += 1


if __name__ == "__main__":
    main()
