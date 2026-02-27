import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

# --- App Title and Sidebar ---
st.set_page_config(page_title="Liquidity Flow Simulator", layout="wide", page_icon="💧")
st.title("💧 Liquidity Flow Simulator")

st.sidebar.header("Simulation Controls")

# Sidebar controls
num_levels = st.sidebar.slider("Number of Price Levels", min_value=10, max_value=100, value=40, step=1)
volatility = st.sidebar.slider("Volatility", min_value=0.01, max_value=0.5, value=0.1, step=0.01)
spoofing = st.sidebar.checkbox("Enable Spoofing (Fake Volume)")
flash_crash = st.sidebar.button("Trigger Flash Crash")

# --- Simulation Parameters ---
num_time_steps = 50
mid_price = 100.0
price_tick = 0.1

# --- Initialize Order Book ---
def simulate_order_book(num_levels, num_time_steps, volatility, spoofing, flash_crash):
    # Price levels centered around mid_price
    price_levels = np.array([mid_price + (i - num_levels // 2) * price_tick for i in range(num_levels)])
    bid_volumes = np.zeros((num_time_steps, num_levels))
    ask_volumes = np.zeros((num_time_steps, num_levels))
    imbalance = np.zeros((num_time_steps, num_levels))
    mid_prices = np.full(num_time_steps, mid_price)

    for t in range(num_time_steps):
        # Simulate mid price movement
        if flash_crash and t > num_time_steps // 4:
            # Flash crash: rapid drop and liquidity wipe
            mid_prices[t] = mid_prices[t-1] - np.random.uniform(1, 3)
            bid_volumes[t, :] = np.random.uniform(0, 2, num_levels)
            ask_volumes[t, :] = np.random.uniform(0, 2, num_levels)
        else:
            # Normal random walk
            mid_prices[t] = mid_prices[t-1] + np.random.normal(0, volatility)
            # Simulate bid/ask volumes with random order flow
            bid_volumes[t, :] = np.abs(np.random.normal(10, 3, num_levels))
            ask_volumes[t, :] = np.abs(np.random.normal(10, 3, num_levels))

            # Imbalance logic: more volume on one side
            imbalance_factor = np.random.uniform(-1, 1)
            if imbalance_factor > 0:
                bid_volumes[t, :] += imbalance_factor * np.linspace(0, 5, num_levels)
            else:
                ask_volumes[t, :] += (-imbalance_factor) * np.linspace(0, 5, num_levels)

            # Spoofing: insert large fake volume spikes
            if spoofing and t % 10 == 0:
                spike_side = np.random.choice(['bid', 'ask'])
                spike_idx = np.random.randint(0, num_levels)
                spike_size = np.random.uniform(50, 100)
                if spike_side == 'bid':
                    bid_volumes[t, spike_idx] += spike_size
                else:
                    ask_volumes[t, spike_idx] += spike_size

        # Imbalance surface (bid - ask)
        imbalance[t, :] = bid_volumes[t, :] - ask_volumes[t, :]

    return price_levels, bid_volumes, ask_volumes, imbalance, mid_prices

# --- Run Simulation ---
price_levels, bid_volumes, ask_volumes, imbalance, mid_prices = simulate_order_book(
    num_levels, num_time_steps, volatility, spoofing, flash_crash
)

# --- Visualization ---
def plot_liquidity_surface(price_levels, bid_volumes, ask_volumes, imbalance, theme="dark"):
    time_axis = np.arange(num_time_steps)
    # Choose colorscale and background
    colorscale = "Viridis"
    bg_color = "#111111"
    font_color = "#FFFFFF"

    # Prepare 3D bar data for Bid, Ask, and Imbalance
    # For bar3d, we need x, y, z, and value arrays (flattened)
    x_grid, y_grid = np.meshgrid(price_levels, time_axis)
    x_flat = x_grid.flatten()
    y_flat = y_grid.flatten()
    bid_flat = bid_volumes.flatten()
    ask_flat = ask_volumes.flatten()
    imb_flat = imbalance.flatten()

    st.subheader("3D Liquidity Bar Graph")
    surface_option = st.radio("Surface Display", ["Bid & Ask", "Imbalance"], horizontal=True)

    # Plotly does not have a native Bar3d, so we use go.Bar3d from plotly.graph_objects (since v5.18+)
    # If not available, fallback to scatter3d with mode='markers' and marker.size for bar effect
    try:
        BidBar = go.Bar3d(
            x=x_flat,
            y=y_flat,
            z=np.zeros_like(bid_flat),
            dx=price_tick,
            dy=1,
            dz=bid_flat,
            name="Bid Liquidity",
            opacity=0.8,
            marker=dict(color=bid_flat, colorscale=colorscale, showscale=False)
        )
        AskBar = go.Bar3d(
            x=x_flat,
            y=y_flat,
            z=np.zeros_like(ask_flat),
            dx=price_tick,
            dy=1,
            dz=ask_flat,
            name="Ask Liquidity",
            opacity=0.8,
            marker=dict(color=ask_flat, colorscale="Inferno", showscale=False)
        )
        ImbBar = go.Bar3d(
            x=x_flat,
            y=y_flat,
            z=np.zeros_like(imb_flat),
            dx=price_tick,
            dy=1,
            dz=imb_flat,
            name="Imbalance",
            opacity=0.7,
            marker=dict(color=imb_flat, colorscale="Cividis", showscale=True)
        )
        bar3d_supported = True
    except Exception:
        # Fallback to scatter3d if Bar3d is not available
        BidBar = go.Scatter3d(
            x=x_flat,
            y=y_flat,
            z=bid_flat/2,
            mode='markers',
            marker=dict(size=6, color=bid_flat, colorscale=colorscale, opacity=0.8),
            name="Bid Liquidity"
        )
        AskBar = go.Scatter3d(
            x=x_flat,
            y=y_flat,
            z=ask_flat/2,
            mode='markers',
            marker=dict(size=6, color=ask_flat, colorscale="Inferno", opacity=0.8),
            name="Ask Liquidity"
        )
        ImbBar = go.Scatter3d(
            x=x_flat,
            y=y_flat,
            z=imb_flat/2,
            mode='markers',
            marker=dict(size=6, color=imb_flat, colorscale="Cividis", opacity=0.7, showscale=True),
            name="Imbalance"
        )
        bar3d_supported = False

    layout = go.Layout(
        title="Liquidity Depth Over Time",
        scene=dict(
            xaxis=dict(title="Price Level", backgroundcolor=bg_color, color=font_color, gridcolor="#333"),
            yaxis=dict(title="Time", backgroundcolor=bg_color, color=font_color, gridcolor="#333"),
            zaxis=dict(title="Volume", backgroundcolor=bg_color, color=font_color, gridcolor="#333"),
            bgcolor=bg_color,
            camera=dict(
                eye=dict(x=1.5, y=1.5, z=1.5)
            )
        ),
        paper_bgcolor=bg_color,
        font=dict(color=font_color, size=14)
    )

    if surface_option == "Bid & Ask":
        fig = go.Figure(data=[BidBar, AskBar], layout=layout)
    else:
        fig = go.Figure(data=[ImbBar], layout=layout)

    st.plotly_chart(fig, width='stretch')

# --- Show Visualization ---
plot_liquidity_surface(price_levels, bid_volumes, ask_volumes, imbalance)

# --- Info ---
st.markdown(
    """
    <div style="background-color:#222222;padding:16px;border-radius:8px;">
    <span style="color:#FFFFFF;font-size:16px;">
    <b>Instructions:</b><br>
    • Adjust simulation parameters in the sidebar.<br>
    • Spoofing adds fake volume spikes.<br>
    • Flash crash wipes liquidity and drops price.<br>
    • Use the surface display toggle to view bid/ask or imbalance.<br>
    • Click 'Play' for animated liquidity evolution.<br>
    </span>
    </div>
    """,
    unsafe_allow_html=True
)
