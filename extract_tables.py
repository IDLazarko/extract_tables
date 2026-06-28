import pandas as pd
import shutil
import re
from pathlib import Path
import click


def clean_report_number(text):
    """Удаляет всё, кроме цифр."""
    if pd.isna(text):
        return ""
    return re.sub(r"\D", "", str(text))


@click.command()
def automate_reports():
    """
    Сбор отчетов с фильтрацией по номеру и длине имени файла.
    """
    BASE_DIR = Path(".")
    CATALOG_DIR = BASE_DIR / "catalog_reports"
    DATA_DIR = BASE_DIR / "data"
    TARGET_DIR = BASE_DIR / "target"
    SRS_FILE = DATA_DIR / "srs.xlsx"

    TARGET_DIR.mkdir(parents=True, exist_ok=True)

    if not SRS_FILE.exists():
        click.secho(f"Ошибка: Файл {SRS_FILE} не найден!", fg="red")
        return

    try:
        df = pd.read_excel(SRS_FILE)

        if "отчет" not in df.columns or "номер(ник)" not in df.columns:
            click.secho(
                "Ошибка: В srs.xlsx должны быть столбцы 'отчет' и 'номер(ник)'",
                fg="red",
            )
            return

        all_folders = [
            f for f in CATALOG_DIR.rglob("*") if f.is_dir() and re.match(r"^\d", f.name)
        ]

        success_count = 0
        error_count = 0

        for _, row in df.iterrows():
            report_id_raw = str(row["отчет"])
            target_name = str(row["номер(ник)"])

            clean_full_id = clean_report_number(report_id_raw)
            if not clean_full_id:
                continue

            last_three_digits = clean_full_id[-3:]
            found_file = None

            for folder in all_folders:
                if clean_report_number(folder.name).startswith(clean_full_id):
                    # Ищем все xlsx в папке
                    for file in folder.glob("*.xlsx"):
                        # КРИТЕРИЙ 1: Начинается с трех цифр
                        # КРИТЕРИЙ 2: Длина имени файла (без учета расширения) <= 12 символов
                        # (увеличил до 12 на случай, если будет '032-Доп.xlsx')
                        file_stem = file.stem

                        if (
                            file_stem.startswith(last_three_digits)
                            and len(file_stem) <= 12
                        ):
                            found_file = file
                            break

                    if found_file:
                        break

            if found_file:
                new_filename = f"{target_name}.xlsx"
                destination = TARGET_DIR / new_filename
                shutil.copy2(found_file, destination)
                click.echo(
                    f"✅ {report_id_raw} (Файл: {found_file.name}) -> {new_filename}"
                )
                success_count += 1
            else:
                click.secho(
                    f"❌ Не найден подходящий файл для № {report_id_raw}", fg="yellow"
                )
                error_count += 1

        click.secho(
            f"\nЗавершено! Успешно: {success_count}, Не найдено: {error_count}",
            fg="green",
            bold=True,
        )

    except Exception as e:
        click.secho(f"Критическая ошибка: {e}", fg="red")


if __name__ == "__main__":
    automate_reports()
