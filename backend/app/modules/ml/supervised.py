"""
Supervised mineral prospectivity model.
Random Forest or XGBoost trained on labeled occurrence data.
"""
import os
from pathlib import Path
from typing import Optional
import numpy as np
import rasterio
import geopandas as gpd
import joblib
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.preprocessing import StandardScaler
from loguru import logger

try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False


class SupervisedProspector:
    """Train RF / XGBoost on known mineral occurrence labels + spectral features."""

    def __init__(self, model_type: str = "random_forest"):
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.feature_names: list[str] = []

    def _extract_features(self, raster_path: str, points_gdf: gpd.GeoDataFrame) -> np.ndarray:
        """Sample raster values at point locations."""
        features = []
        with rasterio.open(raster_path) as src:
            self.feature_names = [f"band_{i}" for i in range(1, src.count + 1)]
            coords = [(geom.x, geom.y) for geom in points_gdf.geometry]
            for val in src.sample(coords):
                features.append(val.tolist())
        return np.array(features, dtype=np.float32)

    def _extract_raster_all(self, raster_path: str) -> tuple[np.ndarray, tuple]:
        """Extract all valid pixels for inference."""
        with rasterio.open(raster_path) as src:
            stack = src.read().astype(np.float32)  # (bands, H, W)
            meta = src.meta.copy()
            shape = (src.height, src.width)

        n_bands = stack.shape[0]
        pixels = stack.reshape(n_bands, -1).T
        valid_mask = np.all(pixels > 0, axis=1)
        return pixels, valid_mask, shape, meta

    def train(
        self,
        raster_path: str,
        labels_path: str,
        model_path: str,
        n_estimators: int = 200,
        test_size: float = 0.2,
        random_state: int = 42,
    ) -> dict:
        # Load labeled occurrences (GeoJSON with 'label' field: 1=occurrence, 0=non-occurrence)
        gdf = gpd.read_file(labels_path)
        if "label" not in gdf.columns:
            raise ValueError("Labels file must contain a 'label' column (0/1)")

        # Ensure CRS matches raster
        with rasterio.open(raster_path) as src:
            raster_crs = src.crs.to_epsg()
        gdf = gdf.to_crs(epsg=raster_crs)

        X = self._extract_features(raster_path, gdf)
        y = gdf["label"].values.astype(int)

        # Remove NaN / zero rows
        valid = np.all(X > 0, axis=1)
        X, y = X[valid], y[valid]

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, stratify=y, random_state=random_state
        )

        X_train_s = self.scaler.fit_transform(X_train)
        X_test_s = self.scaler.transform(X_test)

        if self.model_type == "xgboost" and XGBOOST_AVAILABLE:
            self.model = xgb.XGBClassifier(
                n_estimators=n_estimators,
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                use_label_encoder=False,
                eval_metric="logloss",
                random_state=random_state,
            )
        else:
            if self.model_type == "xgboost" and not XGBOOST_AVAILABLE:
                logger.warning("XGBoost not available, using RandomForest")
            self.model = RandomForestClassifier(
                n_estimators=n_estimators,
                max_depth=None,
                min_samples_split=5,
                n_jobs=-1,
                random_state=random_state,
            )

        self.model.fit(X_train_s, y_train)

        y_pred = self.model.predict(X_test_s)
        y_proba = self.model.predict_proba(X_test_s)[:, 1]

        report = classification_report(y_test, y_pred, output_dict=True)
        try:
            auc = roc_auc_score(y_test, y_proba)
        except Exception:
            auc = None

        # Feature importances
        fi = {}
        if hasattr(self.model, "feature_importances_"):
            fi = {name: float(imp) for name, imp in zip(self.feature_names, self.model.feature_importances_)}

        # Save model + scaler
        Path(model_path).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump({"model": self.model, "scaler": self.scaler, "feature_names": self.feature_names}, model_path)

        metrics = {
            "accuracy": report["accuracy"],
            "f1_score": report.get("1", {}).get("f1-score"),
            "precision": report.get("1", {}).get("precision"),
            "recall": report.get("1", {}).get("recall"),
            "auc_roc": auc,
            "n_train": len(X_train),
            "n_test": len(X_test),
            "feature_importances": fi,
        }
        logger.info(f"Model trained: accuracy={metrics['accuracy']:.3f}, AUC={auc}")
        return metrics

    def predict(
        self,
        raster_path: str,
        model_path: str,
        output_dir: str,
        output_format: str = "geotiff",
    ) -> str:
        saved = joblib.load(model_path)
        self.model = saved["model"]
        self.scaler = saved["scaler"]

        pixels, valid_mask, shape, meta = self._extract_raster_all(raster_path)
        valid_pixels = pixels[valid_mask]

        valid_pixels_s = self.scaler.transform(valid_pixels)
        proba = self.model.predict_proba(valid_pixels_s)[:, 1]

        prob_map = np.zeros(shape[0] * shape[1], dtype=np.float32)
        prob_map[valid_mask] = proba
        prob_map = prob_map.reshape(shape)

        Path(output_dir).mkdir(parents=True, exist_ok=True)
        out_path = os.path.join(output_dir, "ml_prospectivity.tif")

        meta_out = meta.copy()
        meta_out.update({"count": 1, "dtype": "float32", "compress": "lzw"})
        with rasterio.open(out_path, "w", **meta_out) as dst:
            dst.write(prob_map, 1)

        logger.info(f"ML prediction saved → {out_path}")
        return out_path
