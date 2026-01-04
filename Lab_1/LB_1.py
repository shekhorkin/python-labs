import os
import random
from concurrent.futures import ProcessPoolExecutor as Pool

import pandas as pd

CATEGORIES = ["A", "B", "C", "D"]

def generate_csv_files(folder: str, n_files: int = 5, rows_per_file: int = 1000) -> list[str]:
    os.makedirs(folder, exist_ok=True)
    paths = []

    for i in range(1, n_files + 1):
        data = {
            "Категория": [random.choice(CATEGORIES) for _ in range(rows_per_file)],
            "Значение": [random.random() * 100 for _ in range(rows_per_file)],  # float 0..100
        }
        df = pd.DataFrame(data)
        path = os.path.join(folder, f"data_{i}.csv")
        df.to_csv(path, index=False)
        paths.append(path)

    return paths


def process_one_file(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)

    grouped = df.groupby("Категория")["Значение"].agg(["median", "std"]).reset_index()

    all_cats = pd.DataFrame({"Категория": CATEGORIES})
    grouped = all_cats.merge(grouped, on="Категория", how="left")

    grouped["файл"] = os.path.basename(path)
    return grouped



def main():
    folder = "csv_files"
    paths = generate_csv_files(folder=folder, n_files=5, rows_per_file=1000)

    with Pool() as pool:
        per_file_results = list(pool.map(process_one_file, paths))

    result_all = pd.concat(per_file_results, ignore_index=True)

    print("Результаты по каждому файлу (по буквам)")

    for file_name, sub in result_all.groupby("файл"):
        print(f"\nФайл: {file_name}")
        print(sub[["Категория", "median", "std"]].to_string(index=False))

    medians_summary = (
        result_all.groupby("Категория")["median"]
        .agg(median_of_medians="median", std_of_medians="std")
        .reset_index()
    )

    print("\nИтог по медианам из всех файлов")
    print(medians_summary.to_string(index=False))


if __name__ == "__main__":
    main()
