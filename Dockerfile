FROM python:3.13.5-slim
WORKDIR /study
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["sh", "-c", "python -m unittest discover -s tests && python scripts/benchmark.py --out data/measurements_new.csv --metadata data/environment_new.json && python scripts/analyze.py --infile data/measurements_new.csv --outdir results/new"]
