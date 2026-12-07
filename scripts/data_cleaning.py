import os
import glob
import re
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]          # project root (scripts/ is one level down)
CLEANED_CSV = ROOT / "data" / "processed" / "warc_session_reports_2023_2026_cleaned.csv"
RAW_DIR = ROOT / "data" / "raw"

def clean_warc_dataset(input_dir=RAW_DIR, output_file=CLEANED_CSV):
    # Находим все CSV-файлы в указанной папке
    files = sorted(glob.glob(os.path.join(input_dir, '*.csv')))

    # Исключаем сам итоговый файл, если он уже был создан ранее
    files = [f for f in files if not f.endswith(os.path.basename(output_file))]

    print(f"Найдено CSV-файлов для обработки: {len(files)}")
    if not files:
        print("CSV-файлы не найдены. Убедитесь, что скрипт находится в одной папке с отчетами.")
        return

    dfs = []

    # Словарь стандартизации названий колонок
    col_mapping = {
        'Timestamp': 'timestamp',
        'Session Date & Time': 'session_datetime',
        "Tutor's ID": 'tutor_id',
        "Tutee's ID": 'tutee_id',
        'Course': 'course',
        "Professor's ID": 'professor_id',
        "Tutee's Year of Study": 'tutee_year_of_study',
        "Tutee's major": 'tutee_major',
        'The student came for': 'student_came_for',
        'The session focused mainly on': 'session_focus',
        'What activities took place in the session (simply put, what did you and the tutee do)?': 'activities_took_place',
        'There was uncredited use of outside sources, including AI.': 'uncredited_ai_sources_use',
        'Please rate the effectiveness of the session.': 'effectiveness_rating',
        'Please provide the reason for the rating above.': 'reason_for_rating',
        "In your opinion, what was the main reason for the student's challenges?": 'main_reason_for_challenges',
        "In your opinion, what should be done to address these challenges?": 'suggested_next_steps'
    }

    for fpath in files:
        fname = os.path.basename(fpath)
        df = pd.read_csv(fpath)

        # Очистка заголовков от случайных пробелов
        df.columns = df.columns.str.strip()

        # Удаление полностью пустых строк (где отсутствует Timestamp)
        if 'Timestamp' in df.columns:
            df = df[df['Timestamp'].notna()].copy()

        # Надежное извлечение года (4 цифры) и семестра (Fall/Spring) через регулярные выражения
        year_match = re.search(r'\d{4}', fname)
        term_match = re.search(r'(Fall|Spring)', fname, re.IGNORECASE)

        academic_year = int(year_match.group(0)) if year_match else 2024
        semester_term = term_match.group(0).capitalize() if term_match else "Unknown"

        report_type = "Writing Fellow" if "Fellow" in fname else "Writing Tutor"

        df['semester'] = semester_term
        df['academic_year'] = academic_year
        df['report_type'] = report_type
        df['source_file'] = fname

        # Переименовываем колонки согласно словарю
        df = df.rename(columns=col_mapping)
        dfs.append(df)

    # Объединяем все таблицы в единый Dataframe
    combined = pd.concat(dfs, ignore_index=True)

    # Заполняем пропуски в опциональных полях
    if 'course' in combined.columns:
        combined['course'] = combined['course'].fillna('N/A (Fellow Consultation)')
    if 'tutee_year_of_study' in combined.columns:
        combined['tutee_year_of_study'] = combined['tutee_year_of_study'].fillna('Not Specified')
    if 'effectiveness_rating' in combined.columns:
        combined['effectiveness_rating'] = pd.to_numeric(combined['effectiveness_rating'], errors='coerce')

    # Очищаем текстовые поля от символов переноса и лишних пробелов
    text_cols = ['tutee_major', 'student_came_for', 'session_focus', 'activities_took_place',
                 'uncredited_ai_sources_use', 'reason_for_rating', 'main_reason_for_challenges', 'suggested_next_steps']

    for c in text_cols:
        if c in combined.columns:
            combined[c] = combined[c].astype(str).str.strip()
            combined[c] = combined[c].replace({'nan': np.nan, 'None': np.nan, '': np.nan})

    # Нормализуем названия специальностей: верхний регистр + замена полных названий на аббревиатуры
    major_to_abbr = {
        'BUSINESS ADMINISTRATION': 'BA',
        'SOFTWARE ENGINEERING': 'SFW',
        'PSYCHOLOGY': 'PSY',
        'LIBERAL ARTS AND SCIENCES': 'LAS',
        'INTERNATIONAL AND BUSINESS LAW': 'IBL',
        'INTERNATIONAL AND COMPARATIVE POLITICS': 'ICP',
        'APPLIED MATHEMATICS AND INFORMATICS': 'AMI',
        'MATH': 'AMI',
        'ECONOMICS': 'ECO',
        'JOURNALISM': 'JOUR',
        'ANTHROPOLOGY': 'ANTH',
        'SOCIOLOGY': 'SOC',
        'TELEVISION, CINEMA AND MEDIA ARTS': 'TCMA',
        'EUROPEAN STUDIES': 'ES',
        'ENVIRONMENTAL SUSTAINABILITY AND CLIMATE SCIENCE': 'ESCS',
        'MA IN TEACHING (MAT)': 'MAT',
        'APPLIED GEOLOGY': 'AGEO',
        'MA IN TALENT MANAGEMENT AND HUMAN POTENTIAL': 'TALENT',
    }

    if 'tutee_major' in combined.columns:
        combined['tutee_major'] = (
            combined['tutee_major']
            .str.upper()
            .str.strip()
            .replace(major_to_abbr)
        )

    # Генерируем уникальный ID для каждой сессии (WARC_00001, WARC_00002 и т.д.)
    combined.insert(0, 'session_id', [f"WARC_{i+1:05d}" for i in range(len(combined))])

    # Оставляем только колонки, нужные для анализа
    desired_order = [
        'session_focus', 'activities_took_place',
        'effectiveness_rating', 'reason_for_rating',
        'main_reason_for_challenges', 'suggested_next_steps'
    ]

    final_cols = [c for c in desired_order if c in combined.columns]
    combined = combined[final_cols]

    # Записываем результат в единственный CSV-файл
    combined.to_csv(output_file, index=False)
    print(f"Готово! Файл '{output_file}' успешно создан и содержит {len(combined)} записей.")

if __name__ == '__main__':
    clean_warc_dataset()
