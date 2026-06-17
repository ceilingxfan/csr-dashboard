# Tech Hours Calculator

A local Streamlit app for calculating regular and overtime hours from service tech and installer reports.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then drag and drop a CSV or Excel report into either upload section.

## What it calculates

- Splits each tech's hours into regular hours and overtime after 40 hours.
- Shows the class that first put each tech into overtime.
- Rounds displayed decimal hours up to the nearest tenth.
- Service tech reports classify work as Residential or Commercial.
- Installer reports classify Activity rows containing shop time as `ShopTime` and meetings/training as `Training`; remaining rows use Business Unit to classify Residential or Commercial.
