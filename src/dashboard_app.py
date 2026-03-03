"""
AWS Cost Explorer Dashboard - Main Application
Flask/Dash web application for real-time AWS cost monitoring
"""

import os
from datetime import datetime, timedelta
import dash
from dash import dcc, html, Input, Output, callback, dash_table
import dash_bootstrap_components as dbc
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from flask import Flask, jsonify, request
import logging
import json
from typing import Dict, Any, List

from aws_cost_analyzer import cost_analyzer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask server
server = Flask(__name__)

# Initialize Dash app with Bootstrap theme
app = dash.Dash(
    __name__,
    server=server,
    external_stylesheets=[dbc.themes.BOOTSTRAP],
    suppress_callback_exceptions=True
)

app.title = "AWS Cost Explorer Dashboard"

# Global data store (in production, use Redis or database)
dashboard_data = {}

def get_fresh_data() -> Dict[str, Any]:
    """Get fresh data from the cost analyzer"""
    global dashboard_data
    try:
        dashboard_data = cost_analyzer.get_dashboard_data()
        return dashboard_data
    except Exception as e:
        logger.error(f"Error fetching data: {e}")
        return dashboard_data or {}

def create_summary_cards(data: Dict[str, Any]) -> List[dbc.Col]:
    """Create summary cards for the dashboard"""
    summary = data.get('summary', {})
    
    cards = [
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Total Monthly Cost", className="card-title"),
                    html.H2(f"${summary.get('total_current_cost', 0):,.2f}", 
                           className="text-primary"),
                    html.P(f"Previous: ${summary.get('total_previous_cost', 0):,.2f}",
                           className="text-muted")
                ])
            ], className="mb-3")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Monthly Change", className="card-title"),
                    html.H2([
                        f"${summary.get('total_change', 0):,.2f}",
                        html.Small(f" ({summary.get('total_change_percentage', 0):+.1f}%)",
                                 className="text-muted ms-2")
                    ], className="text-success" if summary.get('total_change', 0) <= 0 else "text-danger"),
                    html.P("Compared to previous month", className="text-muted")
                ])
            ], className="mb-3")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Active Accounts", className="card-title"),
                    html.H2(summary.get('total_accounts', 0), className="text-info"),
                    html.P("Monitoring accounts", className="text-muted")
                ])
            ], className="mb-3")
        ], width=3),
        
        dbc.Col([
            dbc.Card([
                dbc.CardBody([
                    html.H4("Last Updated", className="card-title"),
                    html.H6(
                        datetime.fromisoformat(summary.get('last_updated', datetime.now().isoformat())).strftime('%m/%d %H:%M'),
                        className="text-secondary"
                    ),
                    html.P("Auto-refresh every 5 min", className="text-muted")
                ])
            ], className="mb-3")
        ], width=3)
    ]
    
    return cards

def create_accounts_table(data: Dict[str, Any]) -> dash_table.DataTable:
    """Create accounts cost table"""
    accounts = data.get('accounts', [])
    
    if not accounts:
        return html.Div("No account data available", className="text-muted")
    
    df = pd.DataFrame(accounts)
    
    # Prepare data for display
    display_data = []
    for _, row in df.iterrows():
        display_data.append({
            'Account': row['account_name'][:30] + '...' if len(row['account_name']) > 30 else row['account_name'],
            'Current Cost': f"${row['current_cost']:,.2f}",
            'Previous Cost': f"${row['previous_cost']:,.2f}",
            'Change ($)': f"${row['cost_change']:,.2f}",
            'Change (%)': f"{row['cost_change_percentage']:+.1f}%",
            'Account ID': row['account_id']
        })
    
    return dash_table.DataTable(
        data=display_data,
        columns=[
            {"name": "Account", "id": "Account"},
            {"name": "Current Cost", "id": "Current Cost", "type": "numeric"},
            {"name": "Previous Cost", "id": "Previous Cost", "type": "numeric"},
            {"name": "Change ($)", "id": "Change ($)", "type": "numeric"},
            {"name": "Change (%)", "id": "Change (%)", "type": "numeric"},
        ],
        style_cell={'textAlign': 'left', 'padding': '10px'},
        style_header={'backgroundColor': 'rgb(230, 230, 230)', 'fontWeight': 'bold'},
        style_data_conditional=[
            {
                'if': {'row_index': i, 'column_id': 'Change (%)'},
                'backgroundColor': '#d4edda' if float(row['Change (%)'][:-1]) <= 0 else '#f8d7da',
                'color': 'black'
            } for i, row in enumerate(display_data)
        ],
        sort_action="native",
        filter_action="native",
        page_size=10,
        id="accounts-table"
    )

def create_cost_comparison_chart(data: Dict[str, Any]) -> dcc.Graph:
    """Create cost comparison chart"""
    accounts = data.get('accounts', [])
    
    if not accounts:
        return dcc.Graph(figure=px.bar(title="No data available"))
    
    df = pd.DataFrame(accounts)
    
    # Create comparison chart
    fig = go.Figure()
    
    fig.add_trace(go.Bar(
        name='Previous Month',
        x=df['account_name'],
        y=df['previous_cost'],
        marker_color='lightblue'
    ))
    
    fig.add_trace(go.Bar(
        name='Current Month',
        x=df['account_name'],
        y=df['current_cost'],
        marker_color='darkblue'
    ))
    
    fig.update_layout(
        title='Account Cost Comparison (Current vs Previous Month)',
        xaxis_title='Accounts',
        yaxis_title='Cost (USD)',
        barmode='group',
        height=500,
        xaxis={'tickangle': 45}
    )
    
    return dcc.Graph(figure=fig, id="cost-comparison-chart")

def create_services_chart(data: Dict[str, Any]) -> dcc.Graph:
    """Create top services pie chart"""
    services = data.get('top_services', {})
    
    if not services:
        return dcc.Graph(figure=px.pie(title="No service data available"))
    
    df = pd.DataFrame(list(services.items()), columns=['Service', 'Cost'])
    
    fig = px.pie(
        df, 
        values='Cost', 
        names='Service', 
        title='Top AWS Services by Cost'
    )
    
    fig.update_traces(textposition='inside', textinfo='percent+label')
    fig.update_layout(height=500)
    
    return dcc.Graph(figure=fig, id="services-chart")

def create_trend_chart(data: Dict[str, Any]) -> dcc.Graph:
    """Create historical trend chart"""
    accounts = data.get('accounts', [])
    
    if not accounts or not accounts[0].get('historical_data'):
        return dcc.Graph(figure=px.line(title="No historical data available"))
    
    # Aggregate historical data across all accounts
    all_months = {}
    
    for account in accounts:
        for hist_data in account.get('historical_data', []):
            month = hist_data['month_name']
            if month not in all_months:
                all_months[month] = 0
            all_months[month] += hist_data['cost']
    
    months = list(all_months.keys())
    costs = list(all_months.values())
    
    fig = px.line(
        x=months,
        y=costs,
        title='Total Cost Trend (All Accounts)',
        labels={'x': 'Month', 'y': 'Cost (USD)'}
    )
    
    fig.update_layout(height=400)
    
    return dcc.Graph(figure=fig, id="trend-chart")

# Define the layout
def create_layout() -> html.Div:
    """Create the main dashboard layout"""
    return dbc.Container([
        # Header
        dbc.Row([
            dbc.Col([
                html.H1("AWS Cost Explorer Dashboard", className="text-center mb-4"),
                html.Hr()
            ])
        ]),
        
        # Summary Cards
        html.Div(id="summary-cards"),
        
        # Charts Row
        dbc.Row([
            dbc.Col([
                html.H3("Cost Comparison by Account"),
                html.Div(id="cost-comparison-chart")
            ], width=8),
            dbc.Col([
                html.H3("Top Services"),
                html.Div(id="services-chart")
            ], width=4)
        ], className="mb-4"),
        
        # Trend Chart
        dbc.Row([
            dbc.Col([
                html.H3("Cost Trend Analysis"),
                html.Div(id="trend-chart")
            ])
        ], className="mb-4"),
        
        # Accounts Table
        dbc.Row([
            dbc.Col([
                html.H3("Account Details"),
                html.Div(id="accounts-table")
            ])
        ]),
        
        # Auto-refresh component
        dcc.Interval(
            id='interval-component',
            interval=5*60*1000,  # Refresh every 5 minutes
            n_intervals=0
        ),
        
        # Data store
        dcc.Store(id='dashboard-data')
        
    ], fluid=True)

app.layout = create_layout()

# Callbacks
@callback(
    Output('dashboard-data', 'data'),
    Input('interval-component', 'n_intervals')
)
def update_data(n):
    """Update dashboard data periodically"""
    return get_fresh_data()

@callback(
    Output('summary-cards', 'children'),
    Input('dashboard-data', 'data')
)
def update_summary_cards(data):
    """Update summary cards"""
    if not data:
        return html.Div("Loading...", className="text-center")
    return dbc.Row(create_summary_cards(data))

@callback(
    Output('cost-comparison-chart', 'children'),
    Input('dashboard-data', 'data')
)
def update_cost_comparison(data):
    """Update cost comparison chart"""
    if not data:
        return html.Div("Loading...")
    return create_cost_comparison_chart(data)

@callback(
    Output('services-chart', 'children'),
    Input('dashboard-data', 'data')
)
def update_services_chart(data):
    """Update services chart"""
    if not data:
        return html.Div("Loading...")
    return create_services_chart(data)

@callback(
    Output('trend-chart', 'children'),
    Input('dashboard-data', 'data')
)
def update_trend_chart(data):
    """Update trend chart"""
    if not data:
        return html.Div("Loading...")
    return create_trend_chart(data)

@callback(
    Output('accounts-table', 'children'),
    Input('dashboard-data', 'data')
)
def update_accounts_table(data):
    """Update accounts table"""
    if not data:
        return html.Div("Loading...")
    return create_accounts_table(data)

# Flask API endpoints
@server.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0'
    })

@server.route('/api/data')
def api_get_data():
    """API endpoint to get dashboard data"""
    try:
        data = get_fresh_data()
        return jsonify(data)
    except Exception as e:
        logger.error(f"API error: {e}")
        return jsonify({'error': str(e)}), 500

@server.route('/api/refresh', methods=['POST'])
def api_refresh_data():
    """API endpoint to force refresh data"""
    try:
        cost_analyzer.clear_cache()
        data = get_fresh_data()
        return jsonify({
            'status': 'success',
            'message': 'Data refreshed successfully',
            'data': data
        })
    except Exception as e:
        logger.error(f"Refresh error: {e}")
        return jsonify({'error': str(e)}), 500

@server.route('/api/accounts')
def api_get_accounts():
    """API endpoint to get account list"""
    try:
        data = dashboard_data.get('accounts', [])
        return jsonify(data)
    except Exception as e:
        logger.error(f"Accounts API error: {e}")
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    # Initialize data on startup
    logger.info("Starting AWS Cost Explorer Dashboard...")
    get_fresh_data()
    
    # Get configuration from environment
    host = os.getenv('DASHBOARD_HOST', '0.0.0.0')
    port = int(os.getenv('DASHBOARD_PORT', 8080))
    debug = os.getenv('FLASK_ENV') == 'development'
    
    logger.info(f"Dashboard starting on {host}:{port}")
    app.run_server(host=host, port=port, debug=debug)