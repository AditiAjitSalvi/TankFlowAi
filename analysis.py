import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime

from shared_utils import init_session_state, to_excel, VAdvanced16

init_session_state()

if st.session_state.results is None:
    st.warning("Please generate a sequence in the 'Configuration' page first.")
else:
    df = st.session_state.results.copy()

    df["AccumulatedTime"] = pd.to_numeric(df["AccumulatedTime"], errors="coerce")
    df["TravelTime"] = pd.to_numeric(df["TravelTime"], errors="coerce")
    if "WaitTime" in df.columns:
        df["WaitTime"] = pd.to_numeric(df["WaitTime"], errors="coerce")
    else:
        df["WaitTime"] = 0.0

    st.divider()

    show_steady_only = st.checkbox(
        " Analyze Steady-State Only (Hide Warmups 900+ and Post-Warmups 100+)",
        value=True,
        help="Filters the analysis to show only real production loads (1, 2, 3...).",
    )

    dip_df = pd.DataFrame()
    lead_times = []
    cycle_times = []
    bottleneck_val = st.session_state.max_cycle_time
    actual_cycle_time = 0.0

    st.markdown(
        '<div class="step-banner"><h3>📊 Actual Dip Time Analytics</h3></div>',
        unsafe_allow_html=True,
    )
    try:
        tanks_list = st.session_state.tanks_df.to_dict("records")
        seq_list = [
            st.session_state.results.columns.tolist()
        ] + st.session_state.results.values.tolist()

        dip_data = VAdvanced16.calculate_actual_dip_times(
            tanks_list, seq_list, max_cycle_time=st.session_state.max_cycle_time
        )

        if dip_data:
            dip_df_all = pd.DataFrame(dip_data)

            if show_steady_only:

                def is_steady_str(lid):
                    try:
                        val = int(float(str(lid).replace("L", "")))
                        return 0 < val < 100
                    except:
                        return False

                dip_df = dip_df_all[dip_df_all["LoadID"].apply(is_steady_str)].copy()
            else:
                dip_df = dip_df_all.copy()

            if not dip_df.empty:
                dip_df["Actual Dip"] = pd.to_numeric(
                    dip_df["Actual Dip"], errors="coerce"
                )
                dip_df["DipIn Time"] = pd.to_numeric(
                    dip_df["DipIn Time"], errors="coerce"
                )
                dip_df["DipOut Time"] = pd.to_numeric(
                    dip_df["DipOut Time"], errors="coerce"
                )

                actual_cycle_time = 0.0
                cycle_times = []
                unload_stn = dip_df["Station No"].max()
                last_stn_df = dip_df[dip_df["Station No"] == unload_stn].sort_values(
                    "DipOut Time"
                )
                if len(last_stn_df) > 1:
                    u_times = last_stn_df["DipOut Time"].tolist()
                    cycle_times = [
                        u_times[i] - u_times[i - 1] for i in range(1, len(u_times))
                    ]
                    actual_cycle_time = sum(cycle_times) / len(cycle_times)
                else:
                    actual_cycle_time = st.session_state.max_cycle_time

                lead_times = []
                for lid in dip_df["LoadID"].unique():
                    load_events = dip_df[dip_df["LoadID"] == lid]
                    if not load_events.empty:
                        lt = (
                            load_events["DipOut Time"].max()
                            - load_events["DipIn Time"].min()
                        )
                        lead_times.append(lt)
                avg_lead_time = sum(lead_times) / len(lead_times) if lead_times else 0.0

                bottleneck_val = st.session_state.max_cycle_time
                avg_actual_dip = dip_df["Actual Dip"].mean()

                kp3, kp4, kp5, kp6 = st.columns(4)
                with kp3:
                    st.metric(
                        "Actual Cycle Time",
                        f"{actual_cycle_time:.1f}s",
                        help="The actual measured average cycle time from steady-state production.",
                    )
                with kp4:
                    st.metric(
                        "Target Cycle Time",
                        f"{bottleneck_val:.1f}s",
                        help="The theoretical bottleneck cycle time.",
                    )
                with kp5:
                    st.metric(
                        "Avg. Lead Time",
                        f"{avg_lead_time:.1f}s",
                        help="Average total processing time per load in steady state.",
                    )
                with kp6:
                    throughput = (
                        (3600 / actual_cycle_time) if actual_cycle_time > 0 else 0
                    )
                    st.metric("Throughput", f"{throughput:.1f} L/hr")

                st.divider()

                st.markdown(
                    '<div class="step-banner"><h3>📐 Dip Time Uniformity Analysis</h3></div>',
                    unsafe_allow_html=True,
                )
                if not dip_df.empty:
                    uniform_df = (
                        dip_df.groupby(["Station No", "Station Name"])
                        .agg(
                            {
                                "LoadID": "count",
                                "Target Dip": "first",
                                "Max Dip (s)": "first",
                                "Actual Dip": ["min", "max", "mean"],
                            }
                        )
                        .reset_index()
                    )

                    uniform_df.columns = [
                        "Station No",
                        "Station",
                        "Loads",
                        "Target Allowed (s)",
                        "Max Allowed (s)",
                        "Min Actual (s)",
                        "Max Actual (s)",
                        "Mean Actual (s)",
                    ]

                    uniform_df["Spread"] = (
                        uniform_df["Max Actual (s)"] - uniform_df["Min Actual (s)"]
                    )

                    def check_uniform(row):
                        spread = row["Spread"]
                        if spread < 1.0:
                            return " Yes"
                        else:
                            dev = spread / 2
                            return f"❌ No (±{dev:.1f} s)"

                    uniform_df["Uniform?"] = uniform_df.apply(check_uniform, axis=1)

                    def style_uniform(row):
                        if "❌ No" in str(row["Uniform?"]):
                            return [
                                "background-color: #4a1d1d; color: #fca5a5; font-weight: bold;"
                            ] * len(row)
                        return [""] * len(row)

                    st.dataframe(
                        uniform_df.style.apply(style_uniform, axis=1),
                        use_container_width=True,
                        hide_index=True,
                    )

                st.divider()

                st.markdown(
                    '<div class="step-banner"><h3>📋 Chronological Dip Log</h3></div>',
                    unsafe_allow_html=True,
                )
                display_cols = [
                    "FlightBar",
                    "Station Name",
                    "DipIn Time",
                    "DipOut Time",
                    "Actual Dip",
                    "Min Dip (s)",
                    "Max Dip (s)",
                    "Target Dip",
                    "Variance",
                    "Status",
                ]
                display_cols = [c for c in display_cols if c in dip_df.columns]
                st.dataframe(
                    dip_df[display_cols], use_container_width=True, hide_index=True
                )

                csv_dip = dip_df.to_csv(index=False).encode("utf-8")

                st.write("")
                st.download_button(
                    label="📥 Download Dip Log (CSV)",
                    data=csv_dip,
                    file_name=f"dip_log_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
                    mime="text/csv",
                    use_container_width=True,
                )

                st.divider()

                s1, s2, s3 = st.columns(3)
                with s1:
                    pass_count = (
                        len(dip_df[dip_df["Status"] == "✅ PASS"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("PASS Status count", pass_count)
                with s2:
                    warn_count = (
                        len(dip_df[dip_df["Status"] == "⚠️ WARN"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("WARN Status count", warn_count)
                with s3:
                    fail_count = (
                        len(dip_df[dip_df["Status"] == "FAIL"])
                        if "Status" in dip_df.columns
                        else 0
                    )
                    st.metric("FAIL Status count", fail_count)

                st.markdown(
                    '<div class="step-banner"><h3>🚂 FlightBar Cycle Summary</h3></div>',
                    unsafe_allow_html=True,
                )

                if lead_times:
                    stats_rows = []
                    for i, fb in enumerate(dip_df["FlightBar"].unique()):
                        fb_df = dip_df[dip_df["FlightBar"] == fb]
                        entry = fb_df["DipIn Time"].min()
                        exit_t = fb_df["DipOut Time"].max()
                        stats_rows.append(
                            {
                                "FlightBar": fb,
                                "Entry Time (s)": entry,
                                "Exit Time (s)": exit_t,
                                "Load Cycle Time (s)": lead_times[i]
                                if i < len(lead_times)
                                else 0.0,
                            }
                        )
                    st.dataframe(
                        pd.DataFrame(stats_rows),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.divider()
                    st.markdown(
                        '<div class="step-banner"><h3>💡 Bottleneck Insights & Recommendations</h3></div>',
                        unsafe_allow_html=True,
                    )

                    summary_df = dip_df.copy()
                    summary_df["Variance_Val"] = pd.to_numeric(
                        summary_df["Variance"].str.replace("s", ""), errors="coerce"
                    )
                    avg_var_by_stn = (
                        summary_df.groupby(["Station No", "Station Name"])[
                            "Variance_Val"
                        ]
                        .mean()
                        .reset_index()
                    )

                    bad_stns = avg_var_by_stn[avg_var_by_stn["Variance_Val"] > 10.0]

                    if not bad_stns.empty:
                        bottlenecks = []
                        for _, row in bad_stns.iterrows():
                            stn_no = row["Station No"]
                            proc_name = row["Station Name"]
                            stn_idx = -1
                            for i, t in enumerate(tanks_list):
                                if str(t.get("station_no")) == str(stn_no):
                                    stn_idx = i
                                    break
                            if stn_idx != -1 and stn_idx < len(tanks_list) - 1:
                                next_p = tanks_list[stn_idx + 1].get("process_name")
                                next_tank_count = sum(
                                    1
                                    for t in tanks_list
                                    if t.get("process_name") == next_p
                                )
                                cur_tank_count = sum(
                                    1
                                    for t in tanks_list
                                    if t.get("process_name") == proc_name
                                )
                                msg = f"⚠️ **{proc_name}** (Stn {stn_no}) is stalling. The Load is waiting for **{next_p}** to clear. Add another **{next_p}** buffer tank."
                                if next_tank_count < cur_tank_count:
                                    msg += " (Pipeline narrowing detected)."
                                bottlenecks.append(msg)
                        for b in sorted(list(set(bottlenecks))):
                            st.warning(b)
                    else:
                        st.success(
                            "✅ **No major bottlenecks detected!** Your current station layout satisfies the process requirements at this load count."
                        )
            else:
                st.info("Analytics data is currently empty.")
        else:
            st.info("No dip events detected in the current sequence.")
    except Exception as dip_err:
        st.error(f"Dip Analytics Error: {dip_err}")

    st.divider()

    try:
        st.markdown(
            '<div class="step-banner"><h3>📈 Cycle Time per Load Pair</h3></div>',
            unsafe_allow_html=True,
        )
        if len(cycle_times) > 0:
            pair_labels = [f"L{i}→L{i + 1}" for i in range(1, len(cycle_times) + 1)]
            ct_df = pd.DataFrame(
                {"Load Pair": pair_labels, "Cycle Time (s)": cycle_times}
            )

            fig_ct = px.bar(
                ct_df,
                x="Load Pair",
                y="Cycle Time (s)",
                title="Inter-Rack Cycle Time at Unload Station",
                text_auto=".1f",
            )
            fig_ct.update_traces(
                marker_color="#3b82f6",
                marker_line_color="#60a5fa",
                marker_line_width=1,
                opacity=0.9,
            )
            fig_ct.add_hline(
                y=bottleneck_val,
                line_dash="dash",
                line_color="#ef4444",
                annotation_text="Target Cycle Time",
                annotation_position="top left",
            )
            fig_ct.update_layout(
                plot_bgcolor="#1e293b",
                paper_bgcolor="#0f172a",
                font=dict(family="Inter, sans-serif", color="#f1f5f9"),
                title_font=dict(size=14, color="#ffffff"),
                xaxis=dict(
                    gridcolor="rgba(255,255,255,0.06)", title_font=dict(size=12)
                ),
                yaxis=dict(
                    gridcolor="rgba(255,255,255,0.06)", title_font=dict(size=12)
                ),
            )
            st.plotly_chart(fig_ct, use_container_width=True)

        st.markdown(
            '<div class="step-banner"><h3>🗺️ Way-Time Diagram (Load x Station)</h3></div>',
            unsafe_allow_html=True,
        )

        if not dip_df.empty:
            fig_way_load = go.Figure()

            unique_loads = sorted(dip_df["LoadID"].unique())
            colors = px.colors.qualitative.Plotly
            load_to_color = {
                lid: colors[i % len(colors)] for i, lid in enumerate(unique_loads)
            }

            for lid in unique_loads:
                fb_df = dip_df[dip_df["LoadID"] == lid]
                for _, row in fb_df.iterrows():
                    stn_name = row["Station Name"]
                    start_t = row["DipIn Time"]
                    end_t = row["DipOut Time"]
                    if pd.notnull(start_t) and pd.notnull(end_t) and end_t > start_t:
                        fig_way_load.add_trace(
                            go.Scatter(
                                x=[start_t, end_t, end_t, start_t, start_t],
                                y=[stn_name, stn_name, stn_name, stn_name, stn_name],
                                fill="toself",
                                fillcolor=load_to_color[lid],
                                line=dict(color=load_to_color[lid], width=1),
                                name=f"Load {lid}",
                                legendgroup=f"Load {lid}",
                                showlegend=False,
                                mode="lines",
                            )
                        )
                        fig_way_load.add_trace(
                            go.Scatter(
                                x=[start_t, end_t],
                                y=[stn_name, stn_name],
                                mode="lines",
                                line=dict(color=load_to_color[lid], width=15),
                                name=f"Load {lid}",
                                legendgroup=f"Load {lid}",
                                showlegend=False,
                            )
                        )

            for lid in unique_loads:
                fig_way_load.add_trace(
                    go.Scatter(
                        x=[None],
                        y=[None],
                        mode="lines",
                        line=dict(color=load_to_color[lid], width=10),
                        name=f"Load {lid}",
                        legendgroup=f"Load {lid}",
                    )
                )

            num_l = len(unique_loads)
            title_text = f"Way-Time Line Diagram for {num_l} Loads ({actual_cycle_time:.0f}s Inter-Rack Cycle Time)"
            fig_way_load.update_layout(
                title=dict(text=title_text, font=dict(size=14, color="#ffffff")),
                xaxis_title="Time (s)",
                yaxis_title="Station",
                height=600,
                plot_bgcolor="#1e293b",
                paper_bgcolor="#0f172a",
                font=dict(family="Inter, sans-serif", color="#f1f5f9"),
                xaxis=dict(
                    gridcolor="rgba(255,255,255,0.06)", title_font=dict(size=12)
                ),
                yaxis=dict(
                    gridcolor="rgba(255,255,255,0.06)", title_font=dict(size=12)
                ),
                showlegend=True,
            )
            st.plotly_chart(fig_way_load, use_container_width=True)

        st.divider()
        st.markdown(
            '<div class="step-banner"><h3>⚙️ Wagon Efficiency & Utilization</h3></div>',
            unsafe_allow_html=True,
        )

        if not df.empty and "Wagon" in df.columns:
            raw_results = st.session_state.results.copy()
            raw_results["AccumulatedTime"] = pd.to_numeric(
                raw_results["AccumulatedTime"], errors="coerce"
            )
            raw_results["TravelTime"] = pd.to_numeric(
                raw_results["TravelTime"], errors="coerce"
            )
            total_horizon = raw_results["AccumulatedTime"].max()

            if total_horizon and total_horizon > 0:
                util_col1, util_col2 = st.columns([2, 1])
                util_data = []
                for wagon in sorted(raw_results["Wagon"].unique()):
                    wagon_df = raw_results[raw_results["Wagon"] == wagon]
                    busy_time = wagon_df[
                        ~wagon_df["Command"].str.upper().str.contains("WAIT", na=False)
                    ]["TravelTime"].sum()
                    util_percent = min(100.0, (busy_time / total_horizon) * 100)
                    util_data.append(
                        {
                            "Wagon": f"Wagon {wagon}",
                            "Utilization %": round(util_percent, 1),
                            "Working Time (s)": round(busy_time, 1),
                        }
                    )

                if util_data:
                    util_df = pd.DataFrame(util_data)
                    with util_col1:
                        fig_util = px.bar(
                            util_df,
                            x="Wagon",
                            y="Utilization %",
                            text_auto=".1f",
                            color="Wagon",
                            title=f"Wagon Utilization (Total Horizon: {total_horizon:.1f}s)",
                            range_y=[0, 105],
                        )
                        fig_util.update_layout(
                            plot_bgcolor="#1e293b",
                            paper_bgcolor="#0f172a",
                            font=dict(family="Inter, sans-serif", color="#f1f5f9"),
                            title_font=dict(size=14, color="#ffffff"),
                            xaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                            yaxis=dict(gridcolor="rgba(255,255,255,0.06)"),
                            showlegend=False,
                        )
                        fig_util.update_traces(
                            marker_line_color="#60a5fa",
                            marker_line_width=1.5,
                            opacity=0.9,
                        )
                        st.plotly_chart(fig_util, use_container_width=True)
                    with util_col2:
                        st.dataframe(util_df, use_container_width=True, hide_index=True)
                else:
                    st.warning(
                        "No utilization data could be calculated from the sequence."
                    )
            else:
                st.info("Waiting for simulation results to calculate utilization...")
        else:
            st.info("Wagon data not available in the current sequence.")

        st.divider()
        st.markdown(
            '<div class="step-banner"><h3>📈 Wagon Execution Path (Stacked View)</h3></div>',
            unsafe_allow_html=True,
        )

        if not df.empty and "Wagon" in df.columns:
            plot_df = df.copy()
            plot_df["Value_Numeric"] = pd.to_numeric(plot_df["Value"], errors="coerce")
            plot_df = plot_df.dropna(subset=["Value_Numeric"]).copy()

            def get_action_label(row):
                t = f"{float(row['AccumulatedTime']):.1f}"
                cmd = str(row["Command"]).upper()
                if "GET" in cmd or "LOAD" in cmd:
                    return f"{t}<br>↑"
                elif "PUT" in cmd or "UNLOAD" in cmd:
                    return f"{t}<br>↓"
                elif "RETURN" in cmd:
                    return "🏠"
                return ""

            plot_df["ActionLabel"] = plot_df.apply(get_action_label, axis=1)
            unique_wagons = sorted(plot_df["Wagon"].unique(), reverse=True)
            chart_height = 200 + (len(unique_wagons) * 160)

            fig_wag_path = px.line(
                plot_df,
                x="AccumulatedTime",
                y="Value_Numeric",
                color="Wagon",
                facet_row="Wagon",
                markers=True,
                line_shape="hv",
                text="ActionLabel",
                labels={"Value_Numeric": "Station", "AccumulatedTime": "Time (s)"},
                title="Wagon Action Timeline (Individual Wagon Lanes)",
                category_orders={"Wagon": unique_wagons},
                height=chart_height,
            )

            fig_wag_path.update_traces(
                textposition="top center",
                textfont_size=11,
                textfont_color="#cccccc",
                marker=dict(size=9, line=dict(width=1, color="#1e3c72")),
            )

            fig_wag_path.update_yaxes(
                matches=None,
                showgrid=True,
                tickmode="linear",
                dtick=5,
                zeroline=False,
                gridcolor="rgba(255,255,255,0.06)",
                tickfont=dict(color="#94a3b8"),
            )

            fig_wag_path.update_xaxes(
                showgrid=True,
                gridcolor="rgba(255,255,255,0.06)",
                tickfont=dict(color="#94a3b8"),
                rangeslider=dict(visible=False),
            )

            fig_wag_path.for_each_annotation(
                lambda a: a.update(
                    text=f"<b>{a.text.split('=')[-1]}</b>",
                    font=dict(size=14, color="#ffffff"),
                )
            )

            fig_wag_path.update_layout(
                plot_bgcolor="#1e293b",
                paper_bgcolor="#0f172a",
                font=dict(family="Inter, sans-serif", color="#f1f5f9"),
                title_font=dict(size=14, color="#ffffff"),
                hovermode="x unified",
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1,
                    bgcolor="rgba(0,0,0,0)",
                    font=dict(color="#f1f5f9"),
                ),
                margin=dict(l=60, r=40, t=60, b=60),
            )

            st.plotly_chart(fig_wag_path, use_container_width=True)
        else:
            st.info("Wagon execution path data not available in the current sequence.")

        st.divider()
        st.markdown(
            '<div class="step-banner"><h3>📦 Export Final Report</h3></div>',
            unsafe_allow_html=True,
        )

        export_dfs = {
            "1. Sequence": df.copy(),
            "2. Dip Log (Variance)": dip_df.copy() if not dip_df.empty else None,
        }

        if "stats_rows" in locals() and stats_rows:
            export_dfs["3. FB Cycle Summary"] = pd.DataFrame(stats_rows)

        if "cycle_times" in locals() and cycle_times:
            export_dfs["4. Cycle Time per Pair"] = pd.DataFrame(
                {
                    "Load Pair": [
                        f"L{i}→L{i + 1}" for i in range(1, len(cycle_times) + 1)
                    ],
                    "Cycle Time (s)": cycle_times,
                }
            )

        if not dip_df.empty:
            way_time_table = dip_df[
                [
                    "LoadID",
                    "Station No",
                    "Station Name",
                    "DipIn Time",
                    "DipOut Time",
                    "Actual Dip",
                ]
            ].copy()
            export_dfs["5. Way-Time Data"] = way_time_table

        excel_data = to_excel(export_dfs)

        st.download_button(
            label="📥 DOWNLOAD COMPREHENSIVE EXCEL REPORT",
            data=excel_data,
            file_name=f"Protovec_Analysis_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
            type="primary",
        )

    except Exception as vis_err:
        st.error(f"Visualization Error: {vis_err}")
