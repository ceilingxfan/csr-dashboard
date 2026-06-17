from decimal import Decimal, InvalidOperation, ROUND_CEILING
import io
import re

import pandas as pd
import streamlit as st


REGULAR_HOUR_LIMIT = Decimal("40")
NO_COLUMN = "(not in report)"
REQUIRED_COLUMN = "(select a column)"

COLUMN_ALIASES = {
    "technician": [
        "technician",
        "technician name",
        "tech",
        "employee",
        "employee name",
        "installer",
        "installer name",
        "name",
    ],
    "hours": [
        "hours",
        "hour",
        "total hours",
        "worked hours",
        "labor hours",
        "payroll hours",
        "actual hours",
        "duration",
        "time",
        "quantity",
        "qty",
    ],
    "business_unit": [
        "business unit",
        "bu",
        "department",
        "division",
        "class",
        "job class",
        "service line",
        "unit",
    ],
    "activity": [
        "activity",
        "activity name",
        "task",
        "description",
        "work type",
        "pay code",
        "paycode",
        "earning",
        "earning code",
    ],
    "date": [
        "date",
        "work date",
        "start date",
        "completed date",
        "job date",
        "clock in date",
        "day",
    ],
}

HOUR_COLUMNS = {
    "Total Hours",
    "Regular Hours",
    "Overtime Hours",
    "Residential Regular Hours",
    "Residential Overtime Hours",
    "Commercial Regular Hours",
    "Commercial Overtime Hours",
    "ShopTime Regular Hours",
    "ShopTime Overtime Hours",
    "Training Regular Hours",
    "Training Overtime Hours",
    "Hours",
}


st.set_page_config(page_title="Tech Hours Calculator", layout="wide")


def normalize_column_name(value):
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def find_column(columns, aliases):
    normalized_columns = {normalize_column_name(column): column for column in columns}
    normalized_aliases = [normalize_column_name(alias) for alias in aliases]

    for alias in normalized_aliases:
        if alias in normalized_columns:
            return normalized_columns[alias]

    for alias in normalized_aliases:
        if len(alias) < 4 or alias == "name":
            continue

        for normalized_column, original_column in normalized_columns.items():
            if alias in normalized_column:
                return original_column

    return None


def read_report(uploaded_file):
    file_name = uploaded_file.name.lower()

    if file_name.endswith(".csv"):
        return pd.read_csv(uploaded_file)

    return pd.read_excel(uploaded_file)


def parse_hours(value):
    if pd.isna(value):
        return None

    if isinstance(value, Decimal):
        return value

    if isinstance(value, (int, float)):
        return Decimal(str(value))

    text = str(value).strip().lower()
    if not text:
        return None

    text = text.replace(",", "")
    colon_match = re.fullmatch(r"(\d+):(\d{1,2})(?::(\d{1,2}))?", text)
    if colon_match:
        hours = Decimal(colon_match.group(1))
        minutes = Decimal(colon_match.group(2))
        seconds = Decimal(colon_match.group(3) or "0")
        return hours + (minutes / Decimal("60")) + (seconds / Decimal("3600"))

    cleaned = (
        text.replace("hours", "")
        .replace("hour", "")
        .replace("hrs", "")
        .replace("hr", "")
        .replace("h", "")
        .strip()
    )

    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def ceil_to_tenth(value):
    decimal_value = value if isinstance(value, Decimal) else Decimal(str(value or 0))
    return (decimal_value * Decimal("10")).to_integral_value(rounding=ROUND_CEILING) / Decimal("10")


def format_hours(value):
    return f"{ceil_to_tenth(value):.1f}"


def decimal_sum(values):
    total = Decimal("0")
    for value in values:
        if isinstance(value, Decimal):
            total += value
        elif pd.notna(value):
            total += Decimal(str(value))
    return total


def text_from_row(row, column_name):
    if not column_name or column_name == NO_COLUMN:
        return ""

    value = row.get(column_name, "")
    if pd.isna(value):
        return ""

    return str(value).strip()


def classify_residential_or_commercial(*values):
    for value in values:
        text = str(value or "").strip().lower()
        if not text:
            continue

        if re.search(r"\bcommercial\b|\bcomm\b", text):
            return "Commercial"

        if re.search(r"\bresidential\b|\bres\b|\bresi\b|\bresd\b", text):
            return "Residential"

    return "Unclassified"


def classify_work(row, business_unit_column, activity_column, is_installer_report):
    activity = text_from_row(row, activity_column)
    business_unit = text_from_row(row, business_unit_column)

    if is_installer_report:
        activity_text = activity.lower()

        if re.search(r"\bshop\b|shoptime|shop time", activity_text):
            return "ShopTime"

        if re.search(r"\bmeeting\b|\bmeetings\b|\btraining\b|\btrain\b|\bsafety\b", activity_text):
            return "Training"

        return classify_residential_or_commercial(business_unit, activity)

    return classify_residential_or_commercial(business_unit, activity)


def build_records(df, technician_column, hours_column, business_unit_column, activity_column, date_column, is_installer_report):
    records = []
    skipped_rows = []

    for source_index, row in df.iterrows():
        technician = text_from_row(row, technician_column)
        hours = parse_hours(row.get(hours_column))

        if not technician:
            skipped_rows.append(
                {
                    "Source Row": source_index + 2,
                    "Reason": "Missing technician/installer name",
                }
            )
            continue

        if hours is None or hours <= 0:
            skipped_rows.append(
                {
                    "Source Row": source_index + 2,
                    "Technician": technician,
                    "Reason": "Missing, zero, negative, or invalid hours",
                }
            )
            continue

        parsed_date = pd.NaT
        display_date = ""
        if date_column and date_column != NO_COLUMN:
            date_value = row.get(date_column)
            parsed_date = pd.to_datetime(date_value, errors="coerce")
            display_date = "" if pd.isna(parsed_date) else parsed_date.strftime("%Y-%m-%d")

        records.append(
            {
                "Technician": technician,
                "Date": display_date,
                "Sort Date": parsed_date,
                "Work Class": classify_work(row, business_unit_column, activity_column, is_installer_report),
                "Business Unit": text_from_row(row, business_unit_column),
                "Activity": text_from_row(row, activity_column),
                "Hours": hours,
                "Source Row": source_index + 2,
                "Original Order": source_index,
            }
        )

    return records, pd.DataFrame(skipped_rows)


def allocate_regular_and_overtime(records):
    running_hours = {}
    first_overtime_class = {}
    allocated_rows = []

    sorted_records = sorted(
        records,
        key=lambda record: (
            record["Technician"].lower(),
            pd.Timestamp.max if pd.isna(record["Sort Date"]) else record["Sort Date"],
            record["Original Order"],
        ),
    )

    for record in sorted_records:
        technician = record["Technician"]
        hours = record["Hours"]
        running_total = running_hours.get(technician, Decimal("0"))

        regular_remaining = max(REGULAR_HOUR_LIMIT - running_total, Decimal("0"))
        regular_hours = min(hours, regular_remaining)
        overtime_hours = hours - regular_hours

        overtime_trigger_class = ""
        if running_total < REGULAR_HOUR_LIMIT and running_total + hours > REGULAR_HOUR_LIMIT:
            overtime_trigger_class = record["Work Class"]
            first_overtime_class[technician] = record["Work Class"]
        elif overtime_hours > 0 and technician not in first_overtime_class:
            first_overtime_class[technician] = record["Work Class"]

        running_hours[technician] = running_total + hours

        allocated_rows.append(
            {
                "Technician": technician,
                "Date": record["Date"],
                "Work Class": record["Work Class"],
                "Business Unit": record["Business Unit"],
                "Activity": record["Activity"],
                "Hours": hours,
                "Regular Hours": regular_hours,
                "Overtime Hours": overtime_hours,
                "Overtime Trigger Class": overtime_trigger_class,
                "Source Row": record["Source Row"],
            }
        )

    return pd.DataFrame(allocated_rows), first_overtime_class


def summarize_by_technician(allocated_df, first_overtime_class, available_classes):
    summary_rows = []

    for technician, rows in allocated_df.groupby("Technician", sort=True):
        overtime_classes = sorted(
            {
                work_class
                for work_class, overtime_hours in zip(rows["Work Class"], rows["Overtime Hours"])
                if overtime_hours > 0
            }
        )
        summary_row = {
            "Technician": technician,
            "Total Hours": decimal_sum(rows["Hours"]),
            "Regular Hours": decimal_sum(rows["Regular Hours"]),
            "Overtime Hours": decimal_sum(rows["Overtime Hours"]),
            "Class That Started Overtime": first_overtime_class.get(technician, ""),
            "Classes With Overtime": ", ".join(overtime_classes),
        }

        for work_class in available_classes:
            class_rows = rows[rows["Work Class"] == work_class]
            summary_row[f"{work_class} Regular Hours"] = decimal_sum(class_rows["Regular Hours"])
            summary_row[f"{work_class} Overtime Hours"] = decimal_sum(class_rows["Overtime Hours"])

        summary_rows.append(summary_row)

    return pd.DataFrame(summary_rows)


def summarize_by_class(allocated_df):
    summary_rows = []

    for (technician, work_class), rows in allocated_df.groupby(["Technician", "Work Class"], sort=True):
        summary_rows.append(
            {
                "Technician": technician,
                "Work Class": work_class,
                "Total Hours": decimal_sum(rows["Hours"]),
                "Regular Hours": decimal_sum(rows["Regular Hours"]),
                "Overtime Hours": decimal_sum(rows["Overtime Hours"]),
            }
        )

    return pd.DataFrame(summary_rows)


def rounded_hours_frame(df):
    rounded_df = df.copy()

    for column in rounded_df.columns:
        if column in HOUR_COLUMNS or column.endswith(" Hours"):
            rounded_df[column] = rounded_df[column].apply(lambda value: float(ceil_to_tenth(value)))

    return rounded_df


def download_button(label, df, file_name, key):
    buffer = io.StringIO()
    df.to_csv(buffer, index=False, float_format="%.1f")
    st.download_button(
        label=label,
        data=buffer.getvalue(),
        file_name=file_name,
        mime="text/csv",
        key=key,
    )


def column_picker(label, columns, detected_column, key, required=False):
    options = [REQUIRED_COLUMN] + list(columns) if required else [NO_COLUMN] + list(columns)

    default_index = 0
    if detected_column in options:
        default_index = options.index(detected_column)

    return st.selectbox(label, options, index=default_index, key=key)


def render_results(allocated_df, skipped_df, first_overtime_class, report_prefix, available_classes):
    summary_df = rounded_hours_frame(summarize_by_technician(allocated_df, first_overtime_class, available_classes))
    class_df = rounded_hours_frame(summarize_by_class(allocated_df))
    detail_df = rounded_hours_frame(allocated_df)

    total_hours = decimal_sum(allocated_df["Hours"])
    regular_hours = decimal_sum(allocated_df["Regular Hours"])
    overtime_hours = decimal_sum(allocated_df["Overtime Hours"])

    metric_1, metric_2, metric_3 = st.columns(3)
    metric_1.metric("Total Hours", format_hours(total_hours))
    metric_2.metric("Regular Hours", format_hours(regular_hours))
    metric_3.metric("Overtime Hours", format_hours(overtime_hours))

    st.subheader("Summary by Tech")
    st.dataframe(summary_df, use_container_width=True, hide_index=True)
    download_button(
        "Download tech summary CSV",
        summary_df,
        f"{report_prefix}_tech_summary.csv",
        f"{report_prefix}-tech-summary",
    )

    st.subheader("Class Breakdown")
    st.dataframe(class_df, use_container_width=True, hide_index=True)
    download_button(
        "Download class breakdown CSV",
        class_df,
        f"{report_prefix}_class_breakdown.csv",
        f"{report_prefix}-class-breakdown",
    )

    with st.expander("Detailed row allocation"):
        st.dataframe(detail_df, use_container_width=True, hide_index=True)
        download_button(
            "Download detailed allocation CSV",
            detail_df,
            f"{report_prefix}_detailed_allocation.csv",
            f"{report_prefix}-detailed-allocation",
        )

    unclassified_count = int((allocated_df["Work Class"] == "Unclassified").sum())
    if unclassified_count:
        st.warning(
            f"{unclassified_count} row(s) could not be classified as Residential, Commercial, ShopTime, or Training. "
            "Review the detailed allocation and adjust the selected Activity or Business Unit columns if needed."
        )

    if not skipped_df.empty:
        with st.expander("Skipped rows"):
            st.dataframe(skipped_df, use_container_width=True, hide_index=True)


def render_upload_section(title, help_text, is_installer_report, key_prefix):
    st.header(title)
    st.write(help_text)

    uploaded_file = st.file_uploader(
        "Drag and drop a CSV or Excel report here",
        type=["csv", "xlsx", "xls"],
        key=f"{key_prefix}-upload",
    )

    if not uploaded_file:
        st.info("Upload a report to calculate regular hours, overtime hours, and the class that started overtime.")
        return

    try:
        df = read_report(uploaded_file)
    except Exception as error:
        st.error(f"Could not read the uploaded report: {error}")
        return

    if df.empty:
        st.warning("The uploaded report does not contain any rows.")
        return

    detected_technician = find_column(df.columns, COLUMN_ALIASES["technician"])
    detected_hours = find_column(df.columns, COLUMN_ALIASES["hours"])
    detected_business_unit = find_column(df.columns, COLUMN_ALIASES["business_unit"])
    detected_activity = find_column(df.columns, COLUMN_ALIASES["activity"])
    detected_date = find_column(df.columns, COLUMN_ALIASES["date"])

    with st.expander("Column mapping", expanded=not detected_technician or not detected_hours):
        technician_column = column_picker(
            "Technician / installer name column",
            df.columns,
            detected_technician,
            f"{key_prefix}-technician-column",
            required=True,
        )
        hours_column = column_picker(
            "Hours column",
            df.columns,
            detected_hours,
            f"{key_prefix}-hours-column",
            required=True,
        )
        business_unit_column = column_picker(
            "Business unit column",
            df.columns,
            detected_business_unit,
            f"{key_prefix}-business-unit-column",
        )
        activity_column = column_picker(
            "Activity column",
            df.columns,
            detected_activity,
            f"{key_prefix}-activity-column",
        )
        date_column = column_picker(
            "Date column for ordering hours",
            df.columns,
            detected_date,
            f"{key_prefix}-date-column",
        )

    if technician_column == REQUIRED_COLUMN or hours_column == REQUIRED_COLUMN:
        st.error("Select both a technician/installer name column and an hours column.")
        return

    available_classes = ["Residential", "Commercial"]
    if is_installer_report:
        available_classes.extend(["ShopTime", "Training"])

    records, skipped_df = build_records(
        df,
        technician_column,
        hours_column,
        business_unit_column,
        activity_column,
        date_column,
        is_installer_report,
    )

    if not records:
        st.warning("No usable rows were found after reading the report.")
        if not skipped_df.empty:
            st.dataframe(skipped_df, use_container_width=True, hide_index=True)
        return

    allocated_df, first_overtime_class = allocate_regular_and_overtime(records)
    render_results(allocated_df, skipped_df, first_overtime_class, key_prefix, available_classes)


def main():
    st.title("Tech Hours Calculator")
    st.caption("Upload payroll or activity reports to split each tech's hours into regular and overtime buckets.")

    st.markdown(
        """
        This calculator uses 40 hours as the regular-hours limit for each tech. Rows are processed by date when a date
        column is selected; otherwise, they are processed in the same order as the uploaded report. Every displayed decimal
        hour is rounded up to the nearest tenth.
        """
    )

    service_tab, installer_tab = st.tabs(["Service Tech Report", "Installer Report"])

    with service_tab:
        render_upload_section(
            "Service Tech Hours",
            "Classifies rows as Residential or Commercial using the selected Business Unit column, with Activity as a fallback.",
            is_installer_report=False,
            key_prefix="service",
        )

    with installer_tab:
        render_upload_section(
            "Installer Hours",
            "Classifies installer rows by Activity first: shop rows become ShopTime and meetings/training rows become Training. "
            "If Activity is neither, Business Unit is used to classify Residential or Commercial.",
            is_installer_report=True,
            key_prefix="installer",
        )


if __name__ == "__main__":
    main()