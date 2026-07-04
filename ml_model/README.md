# PhishGuard — ML Model

## Quick start

```bash
cd ml_model
pip install -r requirements.txt

# Train with synthetic demo data (no dataset needed)
python train.py --demo

# Train with a real CSV dataset
python train.py --dataset data/phishing_dataset.csv --model rf
```

Outputs `model.pkl` in this directory.

## Real datasets

| Dataset | URL |
|---------|-----|
| Kaggle Phishing URLs | https://www.kaggle.com/datasets/taruntiwarihp/phishing-site-urls |
| UCI Phishing Websites | https://archive.ics.uci.edu/ml/datasets/phishing+websites |
| PhishTank | https://phishtank.org/developer_info.php |

Download any CSV with columns `url` and `label` (0=safe, 1=phishing).

## Classifier options

| Flag | Model |
|------|-------|
| `--model rf` | Random Forest (default, best accuracy) |
| `--model lr` | Logistic Regression (fastest, interpretable) |
| `--model gb` | Gradient Boosting (highest AUC, slower) |
