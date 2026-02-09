#!/usr/bin/env python3
"""
Multipurpose Chart Data Tool (v8 - Robust Parallel Downloader)
- Fixed CLI subparser conflict
- Dynamic estimation for all bar sizes
- Enhanced graceful shutdown
"""

import os
import sys
import time
import argparse
import pandas as pd
import json
import concurrent.futures
import hashlib
import threading
import signal
from datetime import datetime, timezone
from threading import Lock

# Add project root to path for okx_modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from okx_modules.config import load_config
from okx_modules.rest_client import OKXRestClient

# Global stop flag
stop_event = threading.Event()

def signal_handler(sig, frame):
    sys.stdout.write("\n\n🛑 Interrupt received! Shutting down gracefully...\n")
    stop_event.set()

signal.signal(signal.SIGINT, signal_handler)

class ProgressTracker:
    def __init__(self, total_segments, total_est_requests):
        self.lock = Lock()
        self.done_segments = 0
        self.done_requests = 0
        self.total_segments = total_segments
        self.total_requests = total_est_requests
        self.start_time = time.time()
        self.last_update = 0

    def update(self, requests=0, segments=0):
        with self.lock:
            self.done_requests += requests
            self.done_segments += segments
            
            now = time.time()
            if now - self.last_update < 0.1 and segments == 0:
                return
            self.last_update = now

            elapsed = now - self.start_time
            
            if self.done_segments >= self.total_segments:
                percent = 100.0
                rem_str = "00:00:00"
            else:
                percent = (self.done_requests / self.total_requests) * 100 if self.total_requests > 0 else 0
                percent = min(percent, 99.9)
                eta = (elapsed / (percent / 100)) - elapsed if percent > 0 else 0
                rem_str = time.strftime("%H:%M:%S", time.gmtime(eta)) if eta < 360000 else "--:--:--"
            
            bar_len = 20
            filled = int(bar_len * percent / 100)
            p_bar = "█" * filled + "░" * (bar_len - filled)
            
            sys.stdout.write(f"\r\033[K   [{p_bar}] {percent:5.1f}% | ETA: {rem_str} | Req: {self.done_requests}/{self.total_requests} | Seg: {self.done_segments}/{self.total_segments}")
            sys.stdout.flush()

class RateLimiter:
    def __init__(self, max_per_second):
        self.interval = 1.0 / max_per_second
        self.next_allowed = time.time()
        self.lock = Lock()

    def wait(self):
        sleep_time = 0
        with self.lock:
            now = time.time()
            if now < self.next_allowed:
                sleep_time = self.next_allowed - now
                self.next_allowed += self.interval
            else:
                self.next_allowed = now + self.interval
        if sleep_time > 0:
            time.sleep(sleep_time)

def build_dataframe(rows):
    if not rows: return pd.DataFrame()
    columns = ["timestamp", "open", "high", "low", "close", "volume", "turnover", "volCcyQuote", "confirm"]
    df = pd.DataFrame(rows, columns=columns)
    df["timestamp"] = df["timestamp"].astype(int)
    for col in ["open", "high", "low", "close", "volume", "turnover"]:
        df[col] = df[col].astype(float)
    df = df.drop_duplicates(subset="timestamp").sort_values("timestamp").reset_index(drop=True)
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df

def download_segment(client, symbol, bar, start_ms, end_ms, limiter, seg_idx, cache_dir, tracker):
    if stop_event.is_set(): return []
    cache_file = os.path.join(cache_dir, f"seg_{seg_idx}.feather")
    
    if os.path.exists(cache_file):
        try:
            df = pd.read_feather(cache_file)
            tracker.update(requests=len(df) // 100, segments=1)
            # CRITICAL FIX: Convert datetime objects back to millisecond strings for the list-of-lists format
            rows = []
            for _, row in df.iterrows():
                ts_ms = str(int(row['timestamp'].timestamp() * 1000))
                rows.append([
                    ts_ms,
                    str(row['open']), str(row['high']), str(row['low']), str(row['close']),
                    str(row['volume']), str(row['turnover']), str(row['volCcyQuote']), str(row['confirm'])
                ])
            return rows
        except Exception: pass

    segment_rows = []
    after_ts = end_ms + 1
    
    while after_ts > start_ms:
        if stop_event.is_set(): break
        limiter.wait()
        try:
            rows = client.get("/api/v5/market/history-candles", 
                              instId=symbol, bar=bar, after=after_ts, limit=100)
            tracker.update(requests=1)
            if not rows: break
            
            filtered = [r for r in rows if int(r[0]) >= start_ms]
            segment_rows.extend(filtered)
            
            if not filtered: break # Reached end of historical data for this pair
            
            oldest_in_batch = int(rows[-1][0])
            if oldest_in_batch <= start_ms or len(filtered) < len(rows):
                break
            after_ts = oldest_in_batch
        except Exception as e:
            if "50011" in str(e): time.sleep(2)
            else: time.sleep(0.5)
            continue
    
    if segment_rows and not stop_event.is_set():
        try:
            df = build_dataframe(segment_rows)
            df.to_feather(cache_file)
        except Exception: pass
    
    tracker.update(segments=1)
    return segment_rows

def parse_date(date_str):
    try: return int(datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).timestamp() * 1000)
    except ValueError: return int(datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() * 1000)

def get_bar_ms(bar_str):
    unit = bar_str[-1]
    val = int(bar_str[:-1])
    if unit == 'm': return val * 60 * 1000
    if unit == 'H': return val * 60 * 60 * 1000
    if unit == 'D': return val * 24 * 60 * 60 * 1000
    if unit == 'W': return val * 7 * 24 * 60 * 60 * 1000
    if unit == 'M': return val * 30 * 24 * 60 * 60 * 1000
    return 60 * 1000

def main():
    parser = argparse.ArgumentParser(description="OKX Chart Data Tool")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Download
    dl = subparsers.add_parser("download")
    dl.add_argument("--symbol", required=True)
    dl.add_argument("--bar", default="1m")
    dl.add_argument("--start", required=True)
    dl.add_argument("--end")
    dl.add_argument("--threads", type=int, default=8)
    dl.add_argument("--format", choices=["feather", "csv"], default="feather")
    dl.add_argument("--output", help="Output path")
    dl.add_argument("--analyze", action="store_true")
    dl.add_argument("--clear-cache", action="store_true")

    # Clear
    cl = subparsers.add_parser("clear")
    cl.add_argument("--symbol", required=True)
    cl.add_argument("--bar", default="1m")
    cl.add_argument("--start", required=True)
    cl.add_argument("--end")

    # Analyze
    az = subparsers.add_parser("analyze")
    az.add_argument("file")

    args = parser.parse_args()

    if args.command == "download":
        config = load_config()
        client = OKXRestClient(config)
        start_ts = parse_date(args.start)
        end_ts = parse_date(args.end) if args.end else int(time.time() * 1000)
        
        job_hash = hashlib.md5(f"{args.symbol}_{args.bar}_{start_ts}_{end_ts}".encode()).hexdigest()[:8]
        cache_dir = f"data/.cache/{args.symbol.replace('-', '_')}_{args.bar}_{job_hash}"
        os.makedirs(cache_dir, exist_ok=True)

        if args.clear_cache:
            import shutil
            if os.path.exists(cache_dir): shutil.rmtree(cache_dir)
            os.makedirs(cache_dir, exist_ok=True)

        # Better Estimation
        bar_ms = get_bar_ms(args.bar)
        total_candles = (end_ts - start_ts) // bar_ms
        est_total_reqs = (total_candles // 100) + 1
        
        segments = []
        curr = start_ts
        step = 30 * 24 * 60 * 60 * 1000 # 30 days
        while curr < end_ts:
            seg_end = min(curr + step, end_ts)
            segments.append((curr, seg_end))
            curr = seg_end + 1

        tracker = ProgressTracker(len(segments), est_total_reqs)
        limiter = RateLimiter(9.5)
        all_rows = []
        start_time = time.time()

        print(f"🚀 Job: {job_hash} | Threads: {args.threads} | Est Reqs: {est_total_reqs}")
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.threads) as executor:
            futures = {executor.submit(download_segment, client, args.symbol, args.bar, 
                                       s[0], s[1], limiter, i, cache_dir, tracker): i for i, s in enumerate(segments)}
            try:
                for future in concurrent.futures.as_completed(futures):
                    if stop_event.is_set(): break
                    all_rows.extend(future.result())
            except KeyboardInterrupt:
                stop_event.set()

        duration = time.time() - start_time
        if stop_event.is_set():
            sys.exit(1)

        if not all_rows:
            print("\nNo data collected.")
            return

        print(f"\n\n✅ Download Complete in {time.strftime('%H:%M:%S', time.gmtime(duration))}. Merging {len(all_rows):,} rows...")
        df = build_dataframe(all_rows)
        
        if args.output:
            output = args.output
        else:
            s_date = datetime.fromtimestamp(start_ts/1000, tz=timezone.utc).strftime('%Y%m%d')
            e_date = datetime.fromtimestamp(end_ts/1000, tz=timezone.utc).strftime('%Y%m%d')
            output = f"data/{args.symbol.replace('-', '_')}_{args.bar}_{s_date}_{e_date}.{args.format}"
        
        if args.format == "feather": df.to_feather(output)
        else: df.to_csv(output, index=False)
        print(f"💾 Saved to {output}")
        if args.analyze: run_analysis(df)

    elif args.command == "clear":
        start_ts = parse_date(args.start)
        end_ts = parse_date(args.end) if args.end else int(time.time() * 1000)
        job_hash = hashlib.md5(f"{args.symbol}_{args.bar}_{start_ts}_{end_ts}".encode()).hexdigest()[:8]
        cache_dir = f"data/.cache/{args.symbol.replace('-', '_')}_{args.bar}_{job_hash}"
        if os.path.exists(cache_dir):
            import shutil
            shutil.rmtree(cache_dir)
            print(f"✅ Cache cleared for Job {job_hash}")
        else: print(f"ℹ️  No cache found for {job_hash}")

    elif args.command == "analyze":
        df = pd.read_feather(args.file) if args.file.endswith(".feather") else pd.read_csv(args.file)
        run_analysis(df)

def run_analysis(df):
    print("\n" + "="*40 + "\n📊 DATA ANALYSIS REPORT\n" + "="*40)
    print(f"Rows: {len(df):,}")
    print(f"Range: {df['timestamp'].iloc[0]} -> {df['timestamp'].iloc[-1]}")
    if len(df) > 1:
        diffs = df['timestamp'].diff().dropna()
        if not diffs[diffs != diffs.mode()[0]].empty:
            print(f"⚠️  Detected gaps.")
        else: print("✅ Continuous data.")
    print("\n--- Price Stats ---\n", df[['open', 'high', 'low', 'close']].describe().loc[['mean', 'min', 'max']])

if __name__ == "__main__":
    main()
