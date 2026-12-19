"""
step5_data_split.py  —  BẢN SỬA (protocol link prediction chuẩn)

So với bản cũ, bản này sửa các lỗi sau:
  1. Chia theo CẶP (học phần, kỹ năng) duy nhất, dùng chung cho cả 4 quan hệ
     -> không còn cảnh cặp là train ở quan hệ A nhưng test ở quan hệ B.
  2. Có tập VALIDATION (train 70% / val 10% / test 20% mỗi fold). Mọi lựa chọn
     (early stopping, checkpoint, siêu tham số, ngưỡng) phải dùng val, KHÔNG dùng test.
  3. Cạnh dùng để message passing (MP) và cạnh dùng làm nhãn dương khi train (SUP)
     tách rời nhau -> loại bỏ đường tắt "có cạnh trực tiếp => dương".
  4. Negative: lấy từ một pool duy nhất không trùng giữa train/val/test, loại trừ
     cạnh dương của CẢ 4 quan hệ, có seed (tái lập được). Mặc định 'typed':
     chỉ lấy học phần/kỹ năng từng xuất hiện ở quan hệ đó (tránh negative quá dễ do
     lệch loại kỹ năng vs kiến thức).
  5. Phân tầng theo học phần: mỗi học phần có cạnh phân bố đều vào các bucket.
  6. Kiểm tra tự động (verify_plan) + in cảnh báo các loại cạnh khác nối tới KyNangESCO
     (có thể mã hóa đáp án), có tuỳ chọn --drop_rel để chạy ablation.

Tương thích ngược: vẫn ghi các thuộc tính train/test_edge_label_index, *_edge_label
để step6/step7 cũ chạy được (nhưng hãy xem phần "VIỆC CẦN SỬA Ở STEP6/STEP7" cuối file).

Cấu trúc mỗi fold_{k}.pt (HeteroData) — với mỗi quan hệ mục tiêu `rel`:
  data[rel].edge_index               cạnh MP khi TRAIN (train_pos trừ sup_pos) + cạnh ngược rev_*
  data[rel].train_pos_edge_index     toàn bộ cạnh dương train
  data[rel].train_sup_edge_index     phần cạnh dương dùng làm nhãn khi train (tách khỏi MP)
  data[rel].mp_val_edge_index        cạnh MP khi VALIDATE  = toàn bộ train_pos
  data[rel].mp_test_edge_index       cạnh MP khi TEST      = train_pos + val_pos
  data[rel].val_pos_edge_index / test_pos_edge_index
  data[rel].train_edge_label_index/label   (sup_pos + train_neg)   [tương thích step6]
  data[rel].val_edge_label_index/label     (val_pos + val_neg)
  data[rel].test_edge_label_index/label    (test_pos + test_neg)   [tương thích step6/7]
  data.known_pairs                   (2, P) mọi cặp dương đã biết của cả 4 quan hệ (để filter khi xếp hạng)
"""
import os
import sys
import json
import copy
import argparse
import numpy as np

if sys.stdout and hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr and hasattr(sys.stderr, 'reconfigure'):
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

SRC_TYPE = "HocPhan"
DST_TYPE = "KyNangESCO"
TARGET_RELATIONS = [
    (SRC_TYPE, "TEACHES_SKILL", DST_TYPE),
    (SRC_TYPE, "TEACHES_KNOWLEDGE", DST_TYPE),
    (SRC_TYPE, "SUPPORTS_SKILL", DST_TYPE),
    (SRC_TYPE, "SUPPORTS_KNOWLEDGE", DST_TYPE),
]


# =====================================================================
#  PHẦN LÕI THUẦN NUMPY (không cần torch -> dễ kiểm thử)
# =====================================================================
def edge_keys(src, dst, n_dst):
    """Mã hóa cặp (src, dst) thành 1 số nguyên duy nhất."""
    return np.asarray(src, dtype=np.int64) * n_dst + np.asarray(dst, dtype=np.int64)


def keys_to_edges(keys, n_dst):
    keys = np.asarray(keys, dtype=np.int64)
    return np.stack([keys // n_dst, keys % n_dst], axis=0)


def assign_buckets(uniq_keys, n_dst, n_buckets, rng):
    """
    Gán mỗi cặp duy nhất vào 1 bucket, PHÂN TẦNG THEO HỌC PHẦN: các cặp của cùng một
    học phần được trải đều (round-robin, offset ngẫu nhiên) qua các bucket.
    """
    src = uniq_keys // n_dst
    bucket = np.empty(uniq_keys.size, dtype=np.int64)
    for c in np.unique(src):
        idx = rng.permutation(np.flatnonzero(src == c))
        off = int(rng.integers(n_buckets))
        bucket[idx] = (off + np.arange(idx.size)) % n_buckets
    return bucket


def sample_neg_keys(n, domain, range_, n_dst, forbidden, gen, tag=""):
    """
    Lấy n cặp âm ngẫu nhiên, không trùng nhau, không thuộc `forbidden`,
    với src ∈ domain, dst ∈ range_.
    """
    if n <= 0:
        return np.empty(0, dtype=np.int64)

    box = domain.size * range_.size
    in_box = np.isin(forbidden // n_dst, domain) & np.isin(forbidden % n_dst, range_)
    free = box - int(np.count_nonzero(in_box))
    if n > int(0.9 * free):
        capped = max(int(0.9 * free), 0)
        print(f"    [CẢNH BÁO] {tag}: cần {n} negative nhưng chỉ còn ~{free} cặp trống -> giảm xuống {capped}")
        n = capped
        if n == 0:
            return np.empty(0, dtype=np.int64)

    got = np.empty(0, dtype=np.int64)
    for _ in range(500):
        m = max(4 * (n - got.size), 256)
        cand = domain[gen.integers(0, domain.size, m)] * n_dst + range_[gen.integers(0, range_.size, m)]
        cand = np.unique(cand)
        cand = cand[~np.isin(cand, forbidden)]
        cand = cand[~np.isin(cand, got)]
        got = np.concatenate([got, cand])
        if got.size >= n:
            break
    else:
        raise RuntimeError(f"{tag}: không lấy đủ {n} negative sau 500 vòng")
    return gen.permutation(got)[:n]


def plan_splits(rel_edges, n_src, n_dst, k_folds=5, seed=42, sup_ratio=0.3,
                neg_train=3, neg_eval=5, neg_mode="typed"):
    """
    rel_edges: {tên_quan_hệ: ndarray (2, E)}  -- cạnh gốc của 4 quan hệ mục tiêu.
    Trả về list (độ dài k_folds) các plan; mỗi plan có plan['rels'][tên] gồm các mảng (2, E):
      train_pos, mp_pos, sup_pos, val_pos, test_pos, train_neg, val_neg, test_neg
    và plan['known_keys'] (mọi cặp dương đã biết, dạng key).
    """
    assert k_folds >= 2
    names = list(rel_edges)
    rel_keys = {n: np.unique(edge_keys(e[0], e[1], n_dst)) for n, e in rel_edges.items() if e.shape[1] > 0}
    names = [n for n in names if n in rel_keys]
    uniq = np.unique(np.concatenate([rel_keys[n] for n in names]))      # mọi cặp dương đã biết

    n_buckets = 2 * k_folds                    # test = 2 bucket (20%), val = 1 bucket (10%), train = 7 bucket
    bucket = assign_buckets(uniq, n_dst, n_buckets, np.random.default_rng(seed))
    pos_in_uniq = {n: np.searchsorted(uniq, rel_keys[n]) for n in names}

    pools = {}
    for n in names:
        s = rel_keys[n] // n_dst
        d = rel_keys[n] % n_dst
        if neg_mode == "typed":
            pools[n] = (np.unique(s), np.unique(d))
        else:
            pools[n] = (np.arange(n_src), np.arange(n_dst))

    plans = []
    for fold in range(k_folds):
        test_b = (2 * fold, 2 * fold + 1)
        val_b = (2 * fold + 2) % n_buckets
        plan = {"fold": fold, "rels": {}, "known_keys": uniq}

        for ri, n in enumerate(names):
            keys = rel_keys[n]
            b = bucket[pos_in_uniq[n]]
            is_test = np.isin(b, test_b)
            is_val = b == val_b
            is_train = ~(is_test | is_val)
            train_k, val_k, test_k = keys[is_train], keys[is_val], keys[is_test]

            # ---- tách MP / SUP trong tập dương train ----
            gen = np.random.default_rng([seed, 1000 + fold, ri])
            if sup_ratio > 0 and train_k.size >= 2:
                perm = gen.permutation(train_k.size)
                n_sup = int(round(sup_ratio * train_k.size))
                n_sup = min(max(n_sup, 1), train_k.size - 1)
                sup_k = train_k[perm[:n_sup]]
                mp_k = train_k[perm[n_sup:]]
            else:                              # chế độ cũ (RÒ RỈ): MP == SUP. Chỉ để đối chứng.
                sup_k, mp_k = train_k, train_k

            # ---- negative: pool duy nhất, không trùng giữa val/test/train ----
            dom, rng_ = pools[n]
            gneg = np.random.default_rng([seed, 2000 + fold, ri])
            val_neg = sample_neg_keys(neg_eval * val_k.size, dom, rng_, n_dst, uniq, gneg, f"fold{fold}/{n}/val")
            forb = np.concatenate([uniq, val_neg])
            test_neg = sample_neg_keys(neg_eval * test_k.size, dom, rng_, n_dst, forb, gneg, f"fold{fold}/{n}/test")
            forb = np.concatenate([forb, test_neg])
            train_neg = sample_neg_keys(neg_train * sup_k.size, dom, rng_, n_dst, forb, gneg, f"fold{fold}/{n}/train")

            plan["rels"][n] = {
                "train_pos": keys_to_edges(train_k, n_dst),
                "mp_pos": keys_to_edges(mp_k, n_dst),
                "sup_pos": keys_to_edges(sup_k, n_dst),
                "val_pos": keys_to_edges(val_k, n_dst),
                "test_pos": keys_to_edges(test_k, n_dst),
                "train_neg": keys_to_edges(train_neg, n_dst),
                "val_neg": keys_to_edges(val_neg, n_dst),
                "test_neg": keys_to_edges(test_neg, n_dst),
            }
        plans.append(plan)
    return plans


def verify_plan(plan, n_dst, sup_ratio=0.3):
    """Kiểm tra không rò rỉ. Ném AssertionError nếu có lỗi."""
    K = lambda e: edge_keys(e[0], e[1], n_dst)
    known = plan["known_keys"]
    tr_all, va_all, te_all, mp_all = [], [], [], []

    for n, p in plan["rels"].items():
        tr, va, te = K(p["train_pos"]), K(p["val_pos"]), K(p["test_pos"])
        mp, sup = K(p["mp_pos"]), K(p["sup_pos"])
        assert not (set(tr) & set(va)) and not (set(tr) & set(te)) and not (set(va) & set(te)), \
            f"{n}: train/val/test dương bị trùng"
        assert set(mp) <= set(tr) and set(sup) <= set(tr), f"{n}: MP/SUP phải là tập con của train"
        if sup_ratio > 0 and tr.size >= 2:
            assert not (set(mp) & set(sup)), f"{n}: MP và SUP trùng nhau (rò rỉ)"
        # negative
        vn, tn, trn = K(p["val_neg"]), K(p["test_neg"]), K(p["train_neg"])
        for nm, arr in (("val_neg", vn), ("test_neg", tn), ("train_neg", trn)):
            assert not np.isin(arr, known).any(), f"{n}: {nm} chứa cạnh dương đã biết"
            assert np.unique(arr).size == arr.size, f"{n}: {nm} có phần tử lặp"
        assert not (set(vn) & set(tn)) and not (set(vn) & set(trn)) and not (set(tn) & set(trn)), \
            f"{n}: negative trùng giữa các tập"
        tr_all.append(tr); va_all.append(va); te_all.append(te); mp_all.append(mp)

    tr_u, va_u, te_u, mp_u = (np.unique(np.concatenate(x)) for x in (tr_all, va_all, te_all, mp_all))
    # nhất quán giữa các quan hệ: một cặp chỉ thuộc đúng một vai trò
    assert not np.isin(va_u, tr_u).any() and not np.isin(te_u, tr_u).any() and not np.isin(te_u, va_u).any(), \
        "Cặp (học phần, kỹ năng) xuất hiện ở các vai trò khác nhau giữa các quan hệ (rò rỉ chéo quan hệ)"
    assert not np.isin(mp_u, va_u).any() and not np.isin(mp_u, te_u).any(), "Cạnh val/test nằm trong đồ thị MP"


def plan_stats(plan, n_src, n_dst):
    """Thống kê cho mỗi fold (dùng để báo cáo dữ liệu trong bài)."""
    K = lambda e: edge_keys(e[0], e[1], n_dst)
    stats = {"fold": plan["fold"], "per_relation": {}}
    tr_pairs = []
    all_src = np.unique(plan["known_keys"] // n_dst)
    for n, p in plan["rels"].items():
        stats["per_relation"][n] = {k.replace("_pos", "").replace("_neg", "_neg"): int(v.shape[1]) for k, v in p.items()}
        tr_pairs.append(K(p["train_pos"]))
    tr_src = np.unique(np.concatenate(tr_pairs) // n_dst)
    no_train = np.setdiff1d(all_src, tr_src)
    stats["n_courses_with_edges"] = int(all_src.size)
    stats["n_courses_without_train_edge"] = int(no_train.size)
    stats["courses_without_train_edge"] = [int(x) for x in no_train]
    return stats


# =====================================================================
#  TIỆN ÍCH CHO step6 / step7 (cần torch, import lười)
# =====================================================================
def edge_index_dict_for(data, phase):
    """
    Trả về edge_index_dict dùng cho message passing theo giai đoạn:
      'train' -> đồ thị nền + cạnh MP (không chứa cạnh SUP)
      'val'   -> đồ thị nền + toàn bộ cạnh train
      'test'  -> đồ thị nền + cạnh train + cạnh val
    """
    assert phase in ("train", "val", "test")
    out = {et: data[et].edge_index for et in data.edge_types}
    if phase == "train":
        return out
    key = "mp_val_edge_index" if phase == "val" else "mp_test_edge_index"
    for (s, name, d) in TARGET_RELATIONS:
        rel = (s, name, d)
        if rel in data.edge_types and key in data[rel]:
            e = data[rel][key]
            out[rel] = e
            out[(d, f"rev_{name}", s)] = e.flip(0)
    return out


def known_dict(data):
    """{học_phần: set(kỹ_năng)} gồm mọi cặp dương đã biết (cả 4 quan hệ) — dùng để filter khi xếp hạng."""
    from collections import defaultdict
    kp = data.known_pairs.cpu().numpy()
    d = defaultdict(set)
    for u, v in zip(kp[0], kp[1]):
        d[int(u)].add(int(v))
    return d


# =====================================================================
#  GHÉP VỚI HeteroData
# =====================================================================
def audit_neighbors(data, rels):
    """In các loại cạnh KHÁC nối tới KyNangESCO: chúng có thể mã hóa đáp án."""
    tgt = set(rels) | {(d, f"rev_{n}", s) for s, n, d in rels}
    sus = [et for et in data.edge_types if et not in tgt and DST_TYPE in (et[0], et[2])]
    print("\n--- Kiểm tra cạnh có thể rò rỉ (không phải 4 quan hệ mục tiêu) nối tới KyNangESCO ---")
    if not sus:
        print("  Không có.")
    for et in sus:
        print(f"  {et}: {data[et].edge_index.size(1)} cạnh")
    if sus:
        print("  >> Nếu các cạnh này được sinh cùng nguồn với TEACHES_*/SUPPORTS_* (vd. đường ConceptTag -> KyNangESCO),")
        print("     mô hình có thể 'đọc' đáp án qua đó. Chạy lại với --drop_rel <tên_quan_hệ> để so sánh (ablation).")
    return sus


def main():
    import torch
    ap = argparse.ArgumentParser(description="Chia dữ liệu link prediction (bản sửa)")
    ap.add_argument("--input", default="../data_processed/04_graph/hetero_graph.pt")
    ap.add_argument("--output_dir", default="../data_processed/05_splits")
    ap.add_argument("--k_folds", type=int, default=5)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--sup_ratio", type=float, default=0.3,
                    help="Tỉ lệ cạnh dương train dùng làm nhãn (tách khỏi MP). 0 = chế độ cũ (RÒ RỈ).")
    ap.add_argument("--neg_train", type=int, default=3)
    ap.add_argument("--neg_eval", type=int, default=5)
    ap.add_argument("--neg_mode", choices=["typed", "uniform"], default="typed")
    ap.add_argument("--drop_rel", nargs="*", default=[],
                    help="Tên quan hệ (phần giữa của edge type) bị loại khỏi đồ thị nền, dùng cho ablation.")
    args = ap.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)
    print("--- 1. Loading Graph ---")
    data = torch.load(args.input, weights_only=False)
    print(f"Loaded graph with {data.num_nodes} nodes and {data.num_edges} edges.")
    if args.sup_ratio <= 0:
        print("!!! sup_ratio=0: cạnh MP trùng cạnh nhãn (chế độ cũ, có rò rỉ). Chỉ dùng để đối chứng. !!!")

    rels = [r for r in TARGET_RELATIONS if r in data.edge_types and data[r].edge_index.size(1) > 0]
    n_src, n_dst = data[SRC_TYPE].num_nodes, data[DST_TYPE].num_nodes
    audit_neighbors(data, rels)

    # đồ thị nền: bỏ 4 quan hệ mục tiêu + cạnh ngược (+ các quan hệ --drop_rel)
    bg = copy.deepcopy(data)
    for (s, n, d) in TARGET_RELATIONS:
        for et in [(s, n, d), (d, f"rev_{n}", s)]:
            if et in bg.edge_types:
                del bg[et]
    for et in list(bg.edge_types):
        if et[1] in args.drop_rel or et[1].replace("rev_", "", 1) in args.drop_rel:
            print(f"  [drop_rel] bỏ {et}")
            del bg[et]
    print(f"Background graph has {bg.num_edges} structural edges.")

    rel_edges = {r[1]: data[r].edge_index.cpu().numpy().astype(np.int64) for r in rels}
    plans = plan_splits(rel_edges, n_src, n_dst, k_folds=args.k_folds, seed=args.seed,
                        sup_ratio=args.sup_ratio, neg_train=args.neg_train,
                        neg_eval=args.neg_eval, neg_mode=args.neg_mode)

    T = lambda a: torch.from_numpy(np.ascontiguousarray(a)).long()
    all_stats = []
    print("\n--- 2. Generating Splits ---")
    for plan in plans:
        fold = plan["fold"]
        print(f"\nProcessing Fold {fold + 1}/{args.k_folds}")
        verify_plan(plan, n_dst, sup_ratio=args.sup_ratio)

        fd = copy.deepcopy(bg)
        for (s, n, d) in rels:
            rel, rev = (s, n, d), (d, f"rev_{n}", s)
            p = plan["rels"][n]

            fd[rel].edge_index = T(p["mp_pos"])
            fd[rev].edge_index = T(p["mp_pos"]).flip(0)

            st = fd[rel]
            st.train_pos_edge_index = T(p["train_pos"])
            st.train_sup_edge_index = T(p["sup_pos"])
            st.val_pos_edge_index = T(p["val_pos"])
            st.test_pos_edge_index = T(p["test_pos"])
            st.mp_val_edge_index = T(p["train_pos"])
            st.mp_test_edge_index = torch.cat([T(p["train_pos"]), T(p["val_pos"])], dim=1)

            def labels(pos, neg):
                idx = torch.cat([T(pos), T(neg)], dim=1)
                lab = torch.cat([torch.ones(pos.shape[1]), torch.zeros(neg.shape[1])])
                return idx, lab

            st.train_edge_label_index, st.train_edge_label = labels(p["sup_pos"], p["train_neg"])
            st.val_edge_label_index, st.val_edge_label = labels(p["val_pos"], p["val_neg"])
            st.test_edge_label_index, st.test_edge_label = labels(p["test_pos"], p["test_neg"])

            print(f"  {n}: MP {p['mp_pos'].shape[1]} | SUP {p['sup_pos'].shape[1]} (+{p['train_neg'].shape[1]} neg) | "
                  f"VAL {p['val_pos'].shape[1]} (+{p['val_neg'].shape[1]} neg) | "
                  f"TEST {p['test_pos'].shape[1]} (+{p['test_neg'].shape[1]} neg)")

        fd.known_pairs = T(keys_to_edges(plan["known_keys"], n_dst))
        stats = plan_stats(plan, n_src, n_dst)
        fd.split_info = {"seed": args.seed, "sup_ratio": args.sup_ratio, "neg_mode": args.neg_mode,
                         "neg_train": args.neg_train, "neg_eval": args.neg_eval, "drop_rel": list(args.drop_rel)}
        print(f"  Học phần không còn cạnh train nào: {stats['n_courses_without_train_edge']}/{stats['n_courses_with_edges']}")
        all_stats.append(stats)

        out = os.path.join(args.output_dir, f"fold_{fold}.pt")
        torch.save(fd, out)
        print(f"Saved Fold {fold} to {out}")

    with open(os.path.join(args.output_dir, "split_stats.json"), "w", encoding="utf-8") as f:
        json.dump({"args": vars(args), "folds": all_stats}, f, ensure_ascii=False, indent=2)
    print("\nData splitting completed successfully! (đã ghi split_stats.json)")


if __name__ == "__main__":
    main()
