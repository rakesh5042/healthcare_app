"""
MSDS 5033 – Healthcare Patient Journey Analyser
Tkinter Desktop Application
"""

import os, sys, textwrap
from datetime import datetime

import tkinter as tk
from tkinter import ttk, messagebox, filedialog

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import matplotlib.gridspec as gridspec
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import seaborn as sns

# ─────────────────────────────────────────────
# DESIGN TOKENS
# ─────────────────────────────────────────────
C = {
    "bg"         : "#F7F9FC",
    "sidebar"    : "#1B2A4A",
    "sidebar_sel": "#243B6A",
    "sidebar_txt": "#C8D6F0",
    "sidebar_acc": "#4A90D9",
    "white"      : "#FFFFFF",
    "card"       : "#FFFFFF",
    "border"     : "#E2E8F2",
    "txt_primary": "#1A2740",
    "txt_muted"  : "#6B7A99",
    "accent1"    : "#2563EB",
    "accent2"    : "#0D9488",
    "accent3"    : "#7C3AED",
    "accent4"    : "#D97706",
    "accent5"    : "#DC2626",
    "green"      : "#059669",
    "chart_pal"  : ["#2563EB","#0D9488","#7C3AED","#D97706","#DC2626"],
}

FONT_FAMILY = "Segoe UI" if sys.platform == "win32" else "Helvetica Neue"
DATASET_PATH = os.path.join("data", "healthcare_patient_journey.csv")

# ─────────────────────────────────────────────
# DATA LAYER
# ─────────────────────────────────────────────

def load_and_clean(path: str) -> pd.DataFrame:
    """Load CSV, clean, and engineer features."""
    df = pd.read_csv(path)
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].str.strip()
    df["gender"]           = df["gender"].str.lower()
    df["admission_type"]   = df["admission_type"].str.lower()
    df["department"]       = df["department"].str.title()
    df["discharge_status"] = df["discharge_status"].str.lower()
    df.drop_duplicates(inplace=True)
    if "total_cost_€" in df.columns:
        df.rename(columns={"total_cost_€": "total_cost"}, inplace=True)
    bins   = [0, 30, 45, 60, 75, 120]
    labels = ["18-30", "31-45", "46-60", "61-75", "76+"]
    df["age_group"] = pd.cut(df["age"], bins=bins, labels=labels, right=True)
    df["high_cost"] = (df["total_cost"] >= df["total_cost"].quantile(0.75)).astype(int)
    return df

# ─────────────────────────────────────────────
# HELPER WIDGETS
# ─────────────────────────────────────────────

def make_card(parent, **kwargs):
    return tk.Frame(parent, bg=C["card"],
                    highlightbackground=C["border"],
                    highlightthickness=1, **kwargs)

def lbl(parent, text, size=11, weight="normal", color=None, **kw):
    color = color or C["txt_primary"]
    return tk.Label(parent, text=text,
                    font=(FONT_FAMILY, size, weight),
                    fg=color, bg=parent["bg"], **kw)

def _configure_treeview_style():
    style = ttk.Style()
    style.configure("App.Treeview",
                    font=(FONT_FAMILY, 10),
                    rowheight=32,
                    background=C["white"],
                    fieldbackground=C["white"],
                    foreground=C["txt_primary"],
                    borderwidth=0,
                    relief="flat")
    style.configure("App.Treeview.Heading",
                    font=(FONT_FAMILY, 9, "bold"),
                    background=C["bg"],
                    foreground=C["txt_muted"],
                    borderwidth=0,
                    relief="flat")
    style.map("App.Treeview",
              background=[("selected", C["accent1"])],
              foreground=[("selected", "white")])

def make_tree(parent, columns, col_widths=None):
    _configure_treeview_style()
    frame = tk.Frame(parent, bg=C["white"])
    tree = ttk.Treeview(frame, columns=columns, show="headings",
                        style="App.Treeview")
    for i, col in enumerate(columns):
        w = col_widths[i] if col_widths else 150
        tree.heading(col, text=col)
        tree.column(col, anchor="center", width=w, minwidth=80)
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="left", fill="y")
    return frame, tree

def insert_rows(tree, rows):
    tree.delete(*tree.get_children())
    for i, row in enumerate(rows):
        tag = "even" if i % 2 == 0 else "odd"
        tree.insert("", "end", values=row, tags=(tag,))
    tree.tag_configure("even", background=C["white"])
    tree.tag_configure("odd",  background="#F0F4FA")

# ─────────────────────────────────────────────
# PAGES
# ─────────────────────────────────────────────

class DashboardPage(tk.Frame):
    def __init__(self, parent, df):
        super().__init__(parent, bg=C["bg"])
        self.df = df
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=32, pady=(26, 2))
        lbl(hdr, "Dashboard", size=19, weight="bold").pack(side="left")
        lbl(hdr, f"   {len(self.df):,} patients  ·  15 variables  ·  5 departments",
            size=9, color=C["txt_muted"]).pack(side="left", pady=4)
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=32, pady=(4, 16))

        # ── KPI cards ──
        kpi_row = tk.Frame(self, bg=C["bg"])
        kpi_row.pack(fill="x", padx=32, pady=(0, 16))

        df = self.df
        chronic_pct  = df["chronic_condition"].mean() * 100
        compl_pct    = df["complications"].mean() * 100
        referred_pct = (df["discharge_status"] == "referred").mean() * 100

        kpis = [
            ("Total Patients",    f"{len(df):,}",                             C["accent1"],  "all records"),
            ("Avg Age",           f"{df['age'].mean():.1f} yrs",              C["accent2"],  f"range {df['age'].min()}–{df['age'].max()}"),
            ("Avg Treatment Cost",f"€{df['total_cost'].mean():,.0f}",          C["accent3"],  f"max €{df['total_cost'].max():,}"),
            ("Chronic Condition", f"{chronic_pct:.1f}%",                      C["accent4"],  "of patients"),
            ("Complication Rate", f"{compl_pct:.1f}%",                        C["accent5"],  "during stay"),
            ("Referred Out",      f"{referred_pct:.1f}%",                     C["txt_muted"],"not recovered in-house"),
        ]
        for title, value, accent, sub in kpis:
            card = make_card(kpi_row, padx=0, pady=0)
            card.pack(side="left", expand=True, fill="both", padx=(0, 10))
            accent_bar = tk.Frame(card, bg=accent, width=4)
            accent_bar.pack(side="left", fill="y")
            inner = tk.Frame(card, bg=C["card"], padx=12, pady=10)
            inner.pack(side="left", fill="both", expand=True)
            tk.Label(inner, text=title, font=(FONT_FAMILY, 8),
                     fg=C["txt_muted"], bg=C["card"]).pack(anchor="w")
            tk.Label(inner, text=value, font=(FONT_FAMILY, 15, "bold"),
                     fg=accent, bg=C["card"]).pack(anchor="w")
            tk.Label(inner, text=sub, font=(FONT_FAMILY, 7),
                     fg=C["txt_muted"], bg=C["card"]).pack(anchor="w")

        # ── Charts row ──
        charts = tk.Frame(self, bg=C["bg"])
        charts.pack(fill="both", expand=True, padx=32, pady=(0, 20))

        left  = make_card(charts, padx=12, pady=10)
        mid   = make_card(charts, padx=12, pady=10)
        right = make_card(charts, padx=12, pady=10)
        left.pack(side="left",  expand=True, fill="both", padx=(0, 10))
        mid.pack(side="left",   expand=True, fill="both", padx=(0, 10))
        right.pack(side="left", expand=True, fill="both")

        self._chart_cost_dept(left)
        self._chart_readmission_dept(mid)
        self._chart_age_distribution(right)

    def _chart_cost_dept(self, parent):
        lbl(parent, "Avg Cost by Department", size=10, weight="bold").pack(anchor="w", pady=(4,6))
        data = self.df.groupby("department")["total_cost"].mean().sort_values()
        fig, ax = plt.subplots(figsize=(3.8, 2.5), dpi=100)
        fig.patch.set_facecolor(C["white"]); ax.set_facecolor(C["white"])
        bars = ax.barh(data.index, data.values, color=C["chart_pal"], height=0.52, edgecolor="none")
        for b in bars:
            ax.text(b.get_width()+25, b.get_y()+b.get_height()/2,
                    f"€{b.get_width():,.0f}", va="center", fontsize=7.5, color=C["txt_muted"])
        ax.set_xlim(0, data.max()*1.22)
        ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"€{x/1000:.0f}k"))
        ax.tick_params(labelsize=8, colors=C["txt_primary"])
        ax.spines[["top","right","bottom"]].set_visible(False)
        ax.spines["left"].set_color(C["border"])
        fig.tight_layout(pad=1.0)
        FigureCanvasTkAgg(fig, master=parent).get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def _chart_readmission_dept(self, parent):
        lbl(parent, "Readmission Rate by Department", size=10, weight="bold").pack(anchor="w", pady=(4,6))
        data = (self.df.groupby("department")["readmitted_30d"].mean()*100).sort_values()
        fig, ax = plt.subplots(figsize=(3.8, 2.5), dpi=100)
        fig.patch.set_facecolor(C["white"]); ax.set_facecolor(C["white"])
        colors = [C["accent5"] if v == data.max() else C["accent2"] for v in data.values]
        bars = ax.barh(data.index, data.values, color=colors, height=0.52, edgecolor="none")
        for b in bars:
            ax.text(b.get_width()+0.2, b.get_y()+b.get_height()/2,
                    f"{b.get_width():.1f}%", va="center", fontsize=7.5, color=C["txt_muted"])
        ax.set_xlim(0, data.max()*1.25)
        ax.tick_params(labelsize=8, colors=C["txt_primary"])
        ax.spines[["top","right","bottom"]].set_visible(False)
        ax.spines["left"].set_color(C["border"])
        fig.tight_layout(pad=1.0)
        FigureCanvasTkAgg(fig, master=parent).get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)

    def _chart_age_distribution(self, parent):
        lbl(parent, "Patient Age Distribution", size=10, weight="bold").pack(anchor="w", pady=(4,6))
        fig, ax = plt.subplots(figsize=(3.8, 2.5), dpi=100)
        fig.patch.set_facecolor(C["white"]); ax.set_facecolor(C["white"])
        ax.hist(self.df["age"], bins=14, color=C["accent1"],
                edgecolor="white", linewidth=0.6, alpha=0.88)
        ax.axvline(self.df["age"].mean(), color=C["accent5"],
                   linewidth=1.4, linestyle="--", label=f'Mean {self.df["age"].mean():.0f}')
        ax.legend(fontsize=7.5, frameon=False)
        ax.set_xlabel("Age", fontsize=8, color=C["txt_muted"])
        ax.set_ylabel("Patients", fontsize=8, color=C["txt_muted"])
        ax.tick_params(labelsize=8, colors=C["txt_primary"])
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color(C["border"])
        fig.tight_layout(pad=1.0)
        FigureCanvasTkAgg(fig, master=parent).get_tk_widget().pack(fill="both", expand=True)
        plt.close(fig)


# ─────────────────────────────────────────────

class AnalysisPage(tk.Frame):
    def __init__(self, parent, df):
        super().__init__(parent, bg=C["bg"])
        self.df = df
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=32, pady=(26, 2))
        lbl(hdr, "Analysis", size=19, weight="bold").pack(side="left")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=32, pady=(4, 14))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=32, pady=(0, 24))
        style = ttk.Style()
        style.configure("TNotebook", background=C["bg"], borderwidth=0)
        style.configure("TNotebook.Tab", font=(FONT_FAMILY, 10),
                        padding=[14, 7], background=C["bg"], foreground=C["txt_muted"])
        style.map("TNotebook.Tab",
                  background=[("selected", C["white"])],
                  foreground=[("selected", C["accent1"])])

        self._tab1_cost(nb)
        self._tab2_readmission(nb)
        self._tab3_satisfaction(nb)
        self._tab4_chronic(nb)
        self._tab5_los(nb)

    def _section(self, nb, tab_title, page_title, subtitle):
        frame = tk.Frame(nb, bg=C["white"])
        lbl(frame, page_title, size=13, weight="bold",
            color=C["txt_primary"]).pack(anchor="w", padx=20, pady=(16,2))
        lbl(frame, subtitle, size=9,
            color=C["txt_muted"]).pack(anchor="w", padx=20, pady=(0,12))
        nb.add(frame, text=f"  {tab_title}  ")
        return frame

    def _tab1_cost(self, nb):
        frame = self._section(nb, "Cost by Department",
                              "Treatment Cost Analysis by Department",
                              "Breakdown of average, median and total costs per clinical department")
        df = self.df.groupby("department")["total_cost"].agg(
            Patients="count", Mean="mean", Median="median",
            Std="std", Min="min", Max="max", Total="sum"
        ).sort_values("Mean", ascending=False).reset_index()

        cols = ["Department","Patients","Avg Cost (€)","Median (€)","Std Dev","Min (€)","Max (€)","Total (€)"]
        widths = [120,80,110,110,90,90,90,120]
        tree_frame, tree = make_tree(frame, cols, widths)
        rows = [
            (r.department, f"{int(r.Patients):,}", f"€{r.Mean:,.0f}",
             f"€{r.Median:,.0f}", f"€{r.Std:,.0f}",
             f"€{r.Min:,.0f}", f"€{r.Max:,.0f}", f"€{r.Total:,.0f}")
            for r in df.itertuples()
        ]
        insert_rows(tree, rows)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0,16))

        # Insight bar
        top = df.iloc[0]
        insight = f"💡  {top.department} has the highest average cost (€{top.Mean:,.0f}), " \
                  f"which is €{top.Mean - df.iloc[-1].Mean:,.0f} more than {df.iloc[-1].department}."
        lbl(frame, insight, size=9, color=C["accent1"]).pack(anchor="w", padx=20, pady=(0,12))

    def _tab2_readmission(self, nb):
        frame = self._section(nb, "Readmission Rates",
                              "30-Day Readmission Rate by Age Group",
                              "Percentage of patients readmitted within 30 days, broken down by age cohort")
        grp = self.df.groupby("age_group", observed=True)["readmitted_30d"].agg(
            Count="count", Readmitted="sum"
        ).reset_index()
        grp["Rate"] = (grp["Readmitted"] / grp["Count"] * 100).round(2)
        grp["Not_Readmitted"] = grp["Count"] - grp["Readmitted"]

        cols = ["Age Group","Total Patients","Readmitted","Not Readmitted","Rate (%)"]
        widths = [100,120,110,130,100]
        tree_frame, tree = make_tree(frame, cols, widths)
        rows = [
            (str(r.age_group), f"{r.Count:,}", f"{r.Readmitted:,}",
             f"{r.Not_Readmitted:,}", f"{r.Rate:.2f}%")
            for r in grp.itertuples()
        ]
        insert_rows(tree, rows)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0,16))

        worst = grp.loc[grp["Rate"].idxmax()]
        insight = f"💡  The {worst.age_group} age group has the highest readmission rate " \
                  f"({worst.Rate:.1f}%). Targeted post-discharge follow-up for this cohort is recommended."
        lbl(frame, insight, size=9, color=C["accent1"]).pack(anchor="w", padx=20, pady=(0,12))

    def _tab3_satisfaction(self, nb):
        frame = self._section(nb, "Satisfaction & Wait",
                              "Patient Satisfaction vs Wait Time",
                              "How wait time quartiles relate to satisfaction scores (1–5 scale)")
        temp = self.df.copy()
        temp["wait_band"] = pd.qcut(temp["wait_time_min"], q=4,
                                    labels=["Q1 (shortest)","Q2","Q3","Q4 (longest)"])
        grp = temp.groupby("wait_band", observed=True)["satisfaction_score"].agg(
            Count="count", Mean="mean", Median="median", Std="std"
        ).reset_index()
        grp["Mean"] = grp["Mean"].round(3)
        corr = self.df["wait_time_min"].corr(self.df["satisfaction_score"])

        cols = ["Wait Band","Patients","Avg Score","Median Score","Std Dev"]
        widths = [130,90,100,110,90]
        tree_frame, tree = make_tree(frame, cols, widths)
        rows = [
            (str(r.wait_band), f"{r.Count:,}", f"{r.Mean:.3f}",
             f"{r.Median:.1f}", f"{r.Std:.3f}")
            for r in grp.itertuples()
        ]
        insert_rows(tree, rows)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0,16))

        direction = "negative" if corr < 0 else "positive"
        insight = f"💡  Pearson correlation = {corr:.4f} ({direction}). " \
                  f"{'Longer wait times are associated with lower satisfaction scores.' if corr < 0 else 'No strong negative trend between wait time and satisfaction.'}"
        lbl(frame, insight, size=9, color=C["accent1"]).pack(anchor="w", padx=20, pady=(0,12))

    def _tab4_chronic(self, nb):
        frame = self._section(nb, "Chronic Conditions",
                              "Impact of Chronic Conditions on Cost & Outcomes",
                              "Comparing patients with and without chronic conditions across key metrics")
        grp = self.df.groupby("chronic_condition").agg(
            Patients=("patient_id","count"),
            Avg_Cost=("total_cost","mean"),
            Avg_LOS=("length_of_stay_days","mean"),
            Readmission_Rate=("readmitted_30d","mean"),
            Complication_Rate=("complications","mean"),
            Avg_Medications=("medication_count","mean"),
        ).reset_index()
        grp["chronic_condition"] = grp["chronic_condition"].map({0:"No Chronic", 1:"Has Chronic"})

        cols = ["Condition","Patients","Avg Cost (€)","Avg Stay (days)","Readmit Rate","Compl. Rate","Avg Medications"]
        widths = [120,90,110,120,100,100,130]
        tree_frame, tree = make_tree(frame, cols, widths)
        rows = [
            (r.chronic_condition, f"{r.Patients:,}", f"€{r.Avg_Cost:,.0f}",
             f"{r.Avg_LOS:.2f}", f"{r.Readmission_Rate*100:.1f}%",
             f"{r.Complication_Rate*100:.1f}%", f"{r.Avg_Medications:.2f}")
            for r in grp.itertuples()
        ]
        insert_rows(tree, rows)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0,16))

        cost_diff = grp.loc[grp["chronic_condition"]=="Has Chronic","Avg_Cost"].values[0] - \
                    grp.loc[grp["chronic_condition"]=="No Chronic","Avg_Cost"].values[0]
        insight = f"💡  Patients with a chronic condition cost on average €{cost_diff:,.0f} more to treat " \
                  f"and have notably higher complication and readmission rates."
        lbl(frame, insight, size=9, color=C["accent1"]).pack(anchor="w", padx=20, pady=(0,12))

    def _tab5_los(self, nb):
        frame = self._section(nb, "Length of Stay",
                              "Length of Stay & Procedures by Department",
                              "Average days admitted, procedures performed and medications prescribed per department")
        grp = self.df.groupby("department").agg(
            Patients=("patient_id","count"),
            Avg_LOS=("length_of_stay_days","mean"),
            Avg_Procedures=("procedures_count","mean"),
            Avg_Medications=("medication_count","mean"),
            Complication_Rate=("complications","mean"),
            Referred_Rate=("discharge_status", lambda x: (x=="referred").mean()),
        ).sort_values("Avg_LOS", ascending=False).reset_index()

        cols = ["Department","Patients","Avg Stay (days)","Avg Procedures","Avg Medications","Compl. %","Referred %"]
        widths = [120,80,120,120,130,90,100]
        tree_frame, tree = make_tree(frame, cols, widths)
        rows = [
            (r.department, f"{r.Patients:,}", f"{r.Avg_LOS:.2f}",
             f"{r.Avg_Procedures:.2f}", f"{r.Avg_Medications:.2f}",
             f"{r.Complication_Rate*100:.1f}%", f"{r.Referred_Rate*100:.1f}%")
            for r in grp.itertuples()
        ]
        insert_rows(tree, rows)
        tree_frame.pack(fill="both", expand=True, padx=20, pady=(0,16))

        top = grp.iloc[0]
        insight = f"💡  {top.department} has the longest average stay ({top.Avg_LOS:.2f} days) " \
                  f"with {top.Complication_Rate*100:.1f}% complication rate."
        lbl(frame, insight, size=9, color=C["accent1"]).pack(anchor="w", padx=20, pady=(0,12))


# ─────────────────────────────────────────────

class VisualizationsPage(tk.Frame):
    def __init__(self, parent, df):
        super().__init__(parent, bg=C["bg"])
        self.df = df
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=32, pady=(26, 2))
        lbl(hdr, "Visualizations", size=19, weight="bold").pack(side="left")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=32, pady=(4, 14))

        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        self._viz1(nb)
        self._viz2(nb)
        self._viz3(nb)
        self._viz4(nb)

    def _embed(self, fig, parent):
        FigureCanvasTkAgg(fig, master=parent).get_tk_widget().pack(
            fill="both", expand=True, padx=16, pady=12)
        plt.close(fig)

    def _tab_frame(self, nb, title):
        f = tk.Frame(nb, bg=C["white"])
        nb.add(f, text=f"  {title}  ")
        return f

    def _viz1(self, nb):
        frame = self._tab_frame(nb, "Cost Analysis")
        lbl(frame, "Treatment Cost by Department", size=12, weight="bold",
            color=C["txt_primary"]).pack(anchor="w", padx=20, pady=(14,4))
        lbl(frame, "Average cost per department with patient volume overlay",
            size=9, color=C["txt_muted"]).pack(anchor="w", padx=20, pady=(0,8))

        data = self.df.groupby("department")["total_cost"].agg(
            mean="mean", count="count").sort_values("mean")

        fig, ax1 = plt.subplots(figsize=(7.5, 3.8), dpi=105)
        fig.patch.set_facecolor(C["white"]); ax1.set_facecolor(C["white"])

        bars = ax1.barh(data.index, data["mean"], color=C["chart_pal"],
                        height=0.5, edgecolor="none")
        for b, cnt in zip(bars, data["count"]):
            ax1.text(b.get_width()+30, b.get_y()+b.get_height()/2,
                     f"€{b.get_width():,.0f}  ({cnt} pts)",
                     va="center", fontsize=9, color=C["txt_muted"])

        ax1.set_xlabel("Average Treatment Cost (€)", fontsize=9, color=C["txt_muted"])
        ax1.set_title("Average Treatment Cost by Department",
                      fontsize=12, fontweight="bold", color=C["txt_primary"], pad=12)
        ax1.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_: f"€{x:,.0f}"))
        ax1.set_xlim(0, data["mean"].max()*1.25)
        ax1.tick_params(labelsize=9, colors=C["txt_primary"])
        ax1.spines[["top","right","bottom"]].set_visible(False)
        ax1.spines["left"].set_color(C["border"])
        fig.tight_layout(pad=1.5)
        self._embed(fig, frame)

    def _viz2(self, nb):
        frame = self._tab_frame(nb, "Readmission Rates")
        lbl(frame, "30-Day Readmission Rate by Age Group", size=12, weight="bold",
            color=C["txt_primary"]).pack(anchor="w", padx=20, pady=(14,4))
        lbl(frame, "Percentage readmitted within 30 days — coloured by severity",
            size=9, color=C["txt_muted"]).pack(anchor="w", padx=20, pady=(0,8))

        grp = self.df.groupby("age_group", observed=True)["readmitted_30d"].mean()*100
        fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=105)
        fig.patch.set_facecolor(C["white"]); ax.set_facecolor(C["white"])

        colors = [C["accent5"] if v == grp.max() else C["accent1"] for v in grp.values]
        x = range(len(grp))
        bars = ax.bar(x, grp.values, color=colors, width=0.48, edgecolor="none")
        for b, v in zip(bars, grp.values):
            ax.text(b.get_x()+b.get_width()/2, b.get_height()+0.25,
                    f"{v:.1f}%", ha="center", fontsize=9, color=C["txt_muted"])

        ax.axhline(grp.mean(), color=C["txt_muted"], linewidth=1.2,
                   linestyle="--", label=f"Overall avg {grp.mean():.1f}%")
        ax.legend(fontsize=8.5, frameon=False)
        ax.set_xticks(list(x))
        ax.set_xticklabels([str(g) for g in grp.index], fontsize=9)
        ax.set_ylabel("Readmission Rate (%)", fontsize=9, color=C["txt_muted"])
        ax.set_title("30-Day Readmission Rate by Age Group",
                     fontsize=12, fontweight="bold", color=C["txt_primary"], pad=12)
        ax.tick_params(labelsize=9, colors=C["txt_primary"])
        ax.spines[["top","right","left"]].set_visible(False)
        ax.spines["bottom"].set_color(C["border"])
        ax.set_ylim(0, grp.max()*1.28)
        fig.tight_layout(pad=1.5)
        self._embed(fig, frame)

    def _viz3(self, nb):
        frame = self._tab_frame(nb, "Satisfaction & Wait")
        lbl(frame, "Patient Satisfaction by Wait Time Quartile", size=12, weight="bold",
            color=C["txt_primary"]).pack(anchor="w", padx=20, pady=(14,4))
        lbl(frame, "Box plot distribution of satisfaction scores across wait-time bands",
            size=9, color=C["txt_muted"]).pack(anchor="w", padx=20, pady=(0,8))

        temp = self.df.copy()
        temp["wait_band"] = pd.qcut(temp["wait_time_min"], q=4,
                                    labels=["Q1\nShortest","Q2","Q3","Q4\nLongest"])
        order = ["Q1\nShortest","Q2","Q3","Q4\nLongest"]

        fig, ax = plt.subplots(figsize=(7.5, 3.8), dpi=105)
        fig.patch.set_facecolor(C["white"]); ax.set_facecolor(C["white"])

        sns.boxplot(data=temp, x="wait_band", y="satisfaction_score",
                    hue="wait_band", palette=C["chart_pal"][:4],
                    order=order, width=0.45, linewidth=1.2,
                    fliersize=3, legend=False, ax=ax)

        ax.set_xlabel("Wait Time Quartile", fontsize=9, color=C["txt_muted"])
        ax.set_ylabel("Satisfaction Score (1–5)", fontsize=9, color=C["txt_muted"])
        ax.set_title("Patient Satisfaction Score by Wait Time Quartile",
                     fontsize=12, fontweight="bold", color=C["txt_primary"], pad=12)
        ax.set_yticks(range(1, 6))
        ax.tick_params(labelsize=9, colors=C["txt_primary"])
        ax.spines[["top","right"]].set_visible(False)
        ax.spines[["left","bottom"]].set_color(C["border"])
        corr = self.df["wait_time_min"].corr(self.df["satisfaction_score"])
        ax.text(0.98, 0.97, f"r = {corr:.4f}", transform=ax.transAxes,
                ha="right", va="top", fontsize=8.5, color=C["txt_muted"])
        fig.tight_layout(pad=1.5)
        self._embed(fig, frame)

    def _viz4(self, nb):
        frame = self._tab_frame(nb, "Chronic vs Cost")
        lbl(frame, "Cost & Outcomes: Chronic vs Non-Chronic Patients", size=12, weight="bold",
            color=C["txt_primary"]).pack(anchor="w", padx=20, pady=(14,4))
        lbl(frame, "Side-by-side comparison of key metrics split by chronic condition status",
            size=9, color=C["txt_muted"]).pack(anchor="w", padx=20, pady=(0,8))

        grp = self.df.groupby("chronic_condition").agg(
            Avg_Cost=("total_cost","mean"),
            Readmission=("readmitted_30d","mean"),
            Complication=("complications","mean"),
            LOS=("length_of_stay_days","mean"),
        ).reset_index()
        labels_g = ["No Chronic", "Has Chronic"]
        metrics  = ["Avg Cost (€/10)","Readmission (%)","Complication (%)","Avg Stay (days)"]

        fig, axes = plt.subplots(1, 4, figsize=(9, 3.2), dpi=105)
        fig.patch.set_facecolor(C["white"])
        values_pairs = [
            (grp["Avg_Cost"].values / 10, "€/10"),
            (grp["Readmission"].values * 100, "%"),
            (grp["Complication"].values * 100, "%"),
            (grp["LOS"].values, "days"),
        ]
        titles = ["Avg Cost", "Readmission Rate", "Complication Rate", "Avg Length of Stay"]
        colors_pair = [C["accent2"], C["accent5"]]

        for ax, (vals, unit), title in zip(axes, values_pairs, titles):
            ax.set_facecolor(C["white"])
            bars = ax.bar(labels_g, vals, color=colors_pair, width=0.5, edgecolor="none")
            for b in bars:
                ax.text(b.get_x()+b.get_width()/2, b.get_height()+vals.max()*0.02,
                        f"{b.get_height():.1f}{unit}", ha="center",
                        fontsize=8, color=C["txt_muted"])
            ax.set_title(title, fontsize=9, fontweight="bold",
                         color=C["txt_primary"], pad=8)
            ax.tick_params(labelsize=8, colors=C["txt_primary"])
            ax.spines[["top","right","left"]].set_visible(False)
            ax.spines["bottom"].set_color(C["border"])
            ax.set_ylim(0, vals.max()*1.3)

        fig.tight_layout(pad=1.4)
        self._embed(fig, frame)


# ─────────────────────────────────────────────

class ReportPage(tk.Frame):
    def __init__(self, parent, df):
        super().__init__(parent, bg=C["bg"])
        self.df = df
        self._report_text = ""
        self._build()

    def _build(self):
        hdr = tk.Frame(self, bg=C["bg"])
        hdr.pack(fill="x", padx=32, pady=(26, 2))
        lbl(hdr, "Report", size=19, weight="bold").pack(side="left")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=32, pady=(4, 14))

        btn_row = tk.Frame(self, bg=C["bg"])
        btn_row.pack(fill="x", padx=32, pady=(0, 12))

        tk.Button(btn_row, text="↻  Regenerate",
                  font=(FONT_FAMILY, 10, "bold"),
                  bg=C["accent1"], fg="white",
                  activebackground=C["accent2"],
                  relief="flat", bd=0, padx=18, pady=8,
                  cursor="hand2", command=self._generate).pack(side="left", padx=(0,10))

        tk.Button(btn_row, text="⬇  Save as .txt",
                  font=(FONT_FAMILY, 10),
                  bg=C["bg"], fg=C["accent1"],
                  activebackground=C["border"],
                  relief="flat", bd=0,
                  highlightbackground=C["accent1"],
                  highlightthickness=1,
                  padx=18, pady=8, cursor="hand2",
                  command=self._save).pack(side="left")

        card = make_card(self)
        card.pack(fill="both", expand=True, padx=32, pady=(0, 24))

        self.text_box = tk.Text(card,
                                font=("Courier New", 10),
                                bg=C["white"], fg=C["txt_primary"],
                                relief="flat", bd=0,
                                padx=22, pady=18,
                                wrap="word",
                                state="disabled")
        sb = ttk.Scrollbar(card, orient="vertical", command=self.text_box.yview)
        self.text_box.configure(yscrollcommand=sb.set)
        self.text_box.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self._generate()

    def _generate(self):
        df   = self.df
        now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Metrics
        total        = len(df)
        avg_age      = df["age"].mean()
        avg_cost     = df["total_cost"].mean()
        readm_rate   = df["readmitted_30d"].mean() * 100
        compl_rate   = df["complications"].mean() * 100
        avg_sat      = df["satisfaction_score"].mean()
        avg_los      = df["length_of_stay_days"].mean()
        chronic_pct  = df["chronic_condition"].mean() * 100
        referred_pct = (df["discharge_status"] == "referred").mean() * 100

        cost_dept    = df.groupby("department")["total_cost"].mean().sort_values(ascending=False)
        top_dept, top_cost = cost_dept.index[0], cost_dept.iloc[0]
        low_dept, low_cost = cost_dept.index[-1], cost_dept.iloc[-1]

        read_age = (df.groupby("age_group", observed=True)["readmitted_30d"].mean()*100).sort_values(ascending=False)
        worst_ag, worst_rt = read_age.index[0], read_age.iloc[0]

        corr    = df["wait_time_min"].corr(df["satisfaction_score"])
        chronic = df.groupby("chronic_condition")["total_cost"].mean()
        cost_gap = chronic[1] - chronic[0]

        compl_dept = (df.groupby("department")["complications"].mean()*100).sort_values(ascending=False)
        top_compl_dept = compl_dept.index[0]

        lines = [
            "=" * 65,
            "  MSDS 5033 — Healthcare Patient Journey Analysis",
            "  Full Summary Report",
            f"  Generated : {now}",
            "=" * 65, "",
            "1. DATASET OVERVIEW",
            "─" * 45,
            f"   Total patients          : {total:,}",
            f"   Average patient age     : {avg_age:.1f} years  (range 18–89)",
            f"   Average treatment cost  : €{avg_cost:,.2f}",
            f"   Average length of stay  : {avg_los:.2f} days",
            f"   Average satisfaction    : {avg_sat:.2f} / 5.00",
            f"   30-day readmission rate : {readm_rate:.1f}%",
            f"   Complication rate       : {compl_rate:.1f}%",
            f"   Has chronic condition   : {chronic_pct:.1f}% of patients",
            f"   Referred (not recovered): {referred_pct:.1f}% of patients",
            "",
            "2. ANALYSIS 1 — COST BY DEPARTMENT",
            "─" * 45,
            f"   Highest avg cost : {top_dept} (€{top_cost:,.2f})",
            f"   Lowest avg cost  : {low_dept} (€{low_cost:,.2f})",
            f"   Cost gap         : €{top_cost - low_cost:,.2f} between top and bottom departments",
            "",
            "3. ANALYSIS 2 — 30-DAY READMISSION",
            "─" * 45,
            f"   Most at-risk cohort : {worst_ag} (readmission rate {worst_rt:.1f}%)",
            f"   Overall rate        : {readm_rate:.1f}%",
        ]

        for ag, rt in read_age.items():
            lines.append(f"   {str(ag):<12} : {rt:.1f}%")

        lines += [
            "",
            "4. ANALYSIS 3 — SATISFACTION & WAIT TIME",
            "─" * 45,
            f"   Pearson r (wait_time vs satisfaction) : {corr:.4f}",
            f"   Interpretation : {'Negative correlation — longer waits reduce satisfaction.' if corr < 0 else 'Weak or positive correlation.'}",
            "",
            "5. ANALYSIS 4 — CHRONIC CONDITION IMPACT",
            "─" * 45,
            f"   Chronic patients pay €{cost_gap:,.0f} more on average",
            f"   Non-chronic avg cost : €{chronic[0]:,.2f}",
            f"   Chronic avg cost     : €{chronic[1]:,.2f}",
            "",
            "6. ANALYSIS 5 — COMPLICATIONS",
            "─" * 45,
            f"   Highest complication dept : {top_compl_dept} ({compl_dept.iloc[0]:.1f}%)",
        ]
        for d, v in compl_dept.items():
            lines.append(f"   {d:<15} : {v:.1f}% complication rate")

        rec = (
            f"   (1) Review cost drivers in {top_dept} — the €{top_cost - low_cost:,.0f} gap "
            f"versus {low_dept} warrants investigation. "
            f"(2) Implement post-discharge support specifically for the {worst_ag} age cohort "
            f"({worst_rt:.1f}% readmission). "
            f"(3) Reduce wait times to improve satisfaction (r={corr:.3f}). "
            f"(4) Prioritise preventive care for chronic patients — they cost €{cost_gap:,.0f} "
            f"more per episode. "
            f"(5) Review clinical protocols in {top_compl_dept} ({compl_dept.iloc[0]:.1f}% "
            f"complication rate)."
        )
        lines += [
            "",
            "7. RECOMMENDATIONS",
            "─" * 45,
        ]
        lines += textwrap.wrap(rec, width=65, subsequent_indent="   ")
        lines += ["", "=" * 65, "  End of Report", "=" * 65]

        self._report_text = "\n".join(lines)
        self.text_box.configure(state="normal")
        self.text_box.delete("1.0", "end")
        self.text_box.insert("1.0", self._report_text)
        self.text_box.configure(state="disabled")

    def _save(self):
        if not self._report_text:
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text file","*.txt")],
            initialfile="healthcare_report.txt"
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._report_text)
            messagebox.showinfo("Saved", f"Report saved to:\n{path}")


# ─────────────────────────────────────────────
# MAIN APP SHELL
# ─────────────────────────────────────────────

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Healthcare Patient Journey Analyser  —  MSDS 5033")
        self.geometry("1200x720")
        self.minsize(960, 600)
        self.configure(bg=C["sidebar"])

        self.df          = None
        self._active_btn = None
        self._nav_btns   = []

        self._build_layout()
        self._load_data()

    def _build_layout(self):
        self.sidebar = tk.Frame(self, bg=C["sidebar"], width=215)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Logo
        logo = tk.Frame(self.sidebar, bg=C["sidebar"])
        logo.pack(fill="x", pady=(26, 8))
        tk.Label(logo, text="⚕", font=(FONT_FAMILY, 24),
                 fg=C["sidebar_acc"], bg=C["sidebar"]).pack()
        tk.Label(logo, text="Patient Journey", font=(FONT_FAMILY, 11, "bold"),
                 fg=C["white"], bg=C["sidebar"]).pack()
        tk.Label(logo, text="MSDS 5033  ·  Python Analytics",
                 font=(FONT_FAMILY, 7), fg=C["sidebar_txt"],
                 bg=C["sidebar"]).pack()

        tk.Frame(self.sidebar, bg=C["sidebar_sel"],
                 height=1).pack(fill="x", padx=18, pady=14)

        nav = [
            ("Dashboard",      "🏠", self._show_dashboard),
            ("Analysis",       "📊", self._show_analysis),
            ("Visualizations", "📈", self._show_viz),
            ("Report",         "📄", self._show_report),
        ]
        for name, icon, cmd in nav:
            self._nav_btns.append(self._make_nav_btn(name, icon, cmd))

        self.status_lbl = tk.Label(self.sidebar, text="Loading…",
                                   font=(FONT_FAMILY, 8),
                                   fg=C["sidebar_txt"], bg=C["sidebar"],
                                   wraplength=185, justify="left")
        self.status_lbl.pack(side="bottom", padx=16, pady=16)

        self.content = tk.Frame(self, bg=C["bg"])
        self.content.pack(side="left", fill="both", expand=True)

    def _make_nav_btn(self, name, icon, cmd):
        f     = tk.Frame(self.sidebar, bg=C["sidebar"], cursor="hand2")
        f.pack(fill="x", padx=10, pady=2)
        ind   = tk.Frame(f, bg=C["sidebar"], width=4)
        ind.pack(side="left", fill="y")
        inner = tk.Frame(f, bg=C["sidebar"], padx=10, pady=10)
        inner.pack(side="left", fill="both", expand=True)
        lbl_w = tk.Label(inner, text=f"{icon}  {name}",
                         font=(FONT_FAMILY, 10), fg=C["sidebar_txt"],
                         bg=C["sidebar"], anchor="w")
        lbl_w.pack(fill="x")

        all_w = [f, inner, lbl_w]

        def on_enter(e):
            if f is not self._active_btn:
                for w in all_w: w.configure(bg=C["sidebar_sel"])
        def on_leave(e):
            if f is not self._active_btn:
                for w in all_w: w.configure(bg=C["sidebar"])
        def on_click(e): cmd()

        for w in all_w:
            w.bind("<Enter>",   on_enter)
            w.bind("<Leave>",   on_leave)
            w.bind("<Button-1>",on_click)

        f._ind   = ind
        f._inner = inner
        f._lbl   = lbl_w
        return f

    def _set_active(self, btn):
        if self._active_btn:
            p = self._active_btn
            for w in [p, p._inner, p._lbl]:
                w.configure(bg=C["sidebar"])
            p._ind.configure(bg=C["sidebar"])
            p._lbl.configure(fg=C["sidebar_txt"])
        self._active_btn = btn
        for w in [btn, btn._inner, btn._lbl]:
            w.configure(bg=C["sidebar_sel"])
        btn._ind.configure(bg=C["sidebar_acc"])
        btn._lbl.configure(fg=C["white"])

    def _clear(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _load_data(self):
        try:
            self.df = load_and_clean(DATASET_PATH)
            self.status_lbl.configure(
                text=f"✓  {len(self.df):,} patients loaded",
                fg="#4ADE80")
            self._show_dashboard()
        except FileNotFoundError:
            self.status_lbl.configure(
                text="✗  File not found.\nCheck path or browse.",
                fg="#F87171")
            self._show_error()

    def _show_error(self):
        self._clear()
        f = tk.Frame(self.content, bg=C["bg"])
        f.pack(expand=True)
        lbl(f, "⚠  Dataset Not Found", size=15, weight="bold",
            color=C["accent5"]).pack(pady=(0,10))
        lbl(f, f"Expected:\n{DATASET_PATH}", size=9,
            color=C["txt_muted"]).pack()
        def browse():
            path = filedialog.askopenfilename(filetypes=[("CSV","*.csv")])
            if path:
                global DATASET_PATH
                DATASET_PATH = path
                self._load_data()
        tk.Button(f, text="Browse for file…",
                  font=(FONT_FAMILY, 10), bg=C["accent1"], fg="white",
                  relief="flat", bd=0, padx=16, pady=8,
                  cursor="hand2", command=browse).pack(pady=16)

    def _show_dashboard(self):
        self._set_active(self._nav_btns[0]); self._clear()
        if self.df is not None:
            DashboardPage(self.content, self.df).pack(fill="both", expand=True)

    def _show_analysis(self):
        self._set_active(self._nav_btns[1]); self._clear()
        if self.df is not None:
            AnalysisPage(self.content, self.df).pack(fill="both", expand=True)

    def _show_viz(self):
        self._set_active(self._nav_btns[2]); self._clear()
        if self.df is not None:
            VisualizationsPage(self.content, self.df).pack(fill="both", expand=True)

    def _show_report(self):
        self._set_active(self._nav_btns[3]); self._clear()
        if self.df is not None:
            ReportPage(self.content, self.df).pack(fill="both", expand=True)


if __name__ == "__main__":
    app = App()
    app.mainloop()
