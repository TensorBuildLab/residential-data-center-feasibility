"""Figures of the paper (results -> figures/*.png).

Colour carries one meaning per figure family: placement (data center blue, homes orange) or operating rule
(no load shifting grey, valley filling aqua, PV following violet). Every legend entry is drawn exactly as the
mark it names.
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from paths import RDC
import common  # noqa: E402
import workload  # noqa: E402

RES, OUT = f'{RDC}/results', f'{RDC}/figures'
C_CEN, C_DIS, INK, MUTED, GRID = '#2a78d6', '#eb6834', '#262624', '#6b6a64', '#e6e5e0'
C_NONE, C_VF, C_PV = '#77766f', '#00b894', '#6a4ce2'
C_FUEL, C_HEATE, C_COOL = '#eb6834', '#f2a600', '#2a78d6'
NAMES = {'miami': 'Miami 1A', 'houston': 'Houston 2A', 'phoenix': 'Phoenix 2B', 'atlanta': 'Atlanta 3A',
         'losangeles': 'Los Angeles 3B', 'baltimore': 'Baltimore 4A', 'seattle': 'Seattle 4C',
         'chicago': 'Chicago 5A', 'denver': 'Denver 5B', 'minneapolis': 'Minneapolis 6A'}
MAIN = ['baltimore', 'seattle', 'chicago', 'denver', 'minneapolis']
SUMMER = np.isin(common.MONTH, [6, 7, 8]); WINTER = np.isin(common.MONTH, [12, 1, 2]); SPRING = np.isin(common.MONTH, [3, 4, 5])
plt.rcParams.update({'font.size': 8, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': MUTED,
                     'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.grid': True, 'grid.color': GRID, 'grid.linewidth': 0.5, 'legend.frameon': False,
                     'font.family': 'DejaVu Sans', 'savefig.dpi': 300, 'axes.axisbelow': True})


def save(fig, name):
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(f'{OUT}/{name}.png', bbox_inches='tight', facecolor='white')
    ex = os.environ.get('FIG_EXPORT')                      # journal files: vector PDF and 600-dpi PNG
    if ex:
        os.makedirs(ex, exist_ok=True)
        num = name.split('_')[0].replace('fig', 'Fig')
        fig.savefig(f'{ex}/{num}.pdf', bbox_inches='tight', facecolor='white')
        fig.savefig(f'{ex}/{num}.png', bbox_inches='tight', facecolor='white', dpi=600)
    plt.close(fig)
    print('wrote', name)


def short(key):
    return NAMES[key].rsplit(' ', 1)[0]


def day_profile(a, mask):
    return np.array([a[mask & (common.HOD == h)].mean() for h in range(24)])


def S():
    return pd.read_csv(f'{RES}/summary.csv')


# ---------------------------------------------------------------------------------------------- Fig. 1
def fig_method():
    """Overview of the method: same IT load and same city, two placements, three levels of comparison."""
    fig, ax = plt.subplots(figsize=(7.2, 5.6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 78); ax.axis('off'); ax.grid(False)
    F_IN, F_CEN, F_DIS, F_OUT, G = '#f3f2ee', '#e3eefb', '#fdebe2', '#eef6f1', '#3d8f6b'

    def box(x, y, w, h, fc, ec, title, lines, tcol=INK):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3,rounding_size=1.0', fc=fc, ec=ec, lw=1.0))
        ax.text(x + 1.5, y + h - 1.5, title, ha='left', va='top', fontsize=7.8, fontweight='bold', color=tcol)
        ax.text(x + 1.5, y + h - 5.0, '\n'.join(lines), ha='left', va='top', fontsize=6.6, color=INK, linespacing=1.42)

    def arrow(x0, y0, x1, y1):
        ax.annotate('', xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle='-|>', color=MUTED, lw=1.0,
                                                                     shrinkA=0, shrinkB=0, mutation_scale=9))

    def band(y, label):
        ax.text(0.6, y, label, ha='center', va='center', fontsize=7, color=MUTED, rotation=90)

    def bus(y, x0, x1, label):
        ax.plot([x0, x1], [y, y], color=MUTED, lw=1.0, solid_capstyle='round')
        ax.text(50, y, label, ha='center', va='center', fontsize=6.6, color=MUTED, style='italic',
                bbox=dict(fc='white', ec='none', pad=1.5), zorder=6)

    # row 1: what is held the same
    band(68.5, 'Held the same')
    box(4, 61, 44, 15.5, F_IN, MUTED, "IT load (the servers' electric power)",
        ['Hourly power of interactive AI inference,',
         'from a production trace, plus batch workloads',
         'Average 70% of rated power',
         'Rule: no load shifting, valley filling, PV following'])
    box(52, 61, 44, 15.5, F_IN, MUTED, 'City',
        ['Typical-year hourly weather',
         'Housing stock: ResStock sample of all dwellings',
         'Rooftop PV: adoption from EIA and county data;',
         'system size and orientation from ResStock'])
    for x in (26, 74):
        ax.plot([x, x], [60.4, 56.5], color=MUTED, lw=1.0)
    bus(56.5, 26, 74, 'identical in both placements')
    for x in (26, 74):
        arrow(x, 56.5, x, 52.9)
    # row 2: placements
    band(40.5, 'Two placements')
    box(4, 29, 44, 23, F_CEN, C_CEN, 'Centralized: one data center', [
        "EnergyPlus data-center model, city's weather",
        'Servers follow the same hourly IT load',
        'Cooling, fans and power conversion add an',
        'hourly overhead (annual PUE 1.11 to 1.14,',
        'or 1.10 for a best-in-class facility)',
        'PV homes keep exporting their surplus'], tcol='#1c5cab')
    box(52, 29, 44, 23, F_DIS, C_DIS, 'Distributed: one server per host home', [
        'Hosts: the third of the PV homes with the',
        'largest annual PV surplus',
        'Each host simulated in ResStock with and',
        'without a 1 kW server as an indoor heat gain',
        'Hourly change in electricity (server, cooling,',
        'heating) and in heating fuel'], tcol='#b84a1c')
    for x in (26, 74):
        ax.plot([x, x], [28.4, 24.5], color=MUTED, lw=1.0)
    bus(24.5, 18.65, 81.35, 'difference between the placements, per MW of servers')
    # row 3: comparison
    band(11, 'Compared on')
    w = 29.3; xs = [4, 4 + w + 2.05, 4 + 2 * (w + 2.05)]
    box(xs[0], 3, w, 17, F_OUT, G, 'RQ1  City load', [
        "Load added to the city's net",
        'residential load: summer and',
        'winter peak, minimum,',
        'daily swing'], tcol='#2b6b4f')
    box(xs[1], 3, w, 17, F_OUT, G, 'RQ2  Surplus PV', [
        "At the host's meter: PV used",
        'by the server, PV exported,',
        'reverse power flow, and the',
        'export-limited case'], tcol='#2b6b4f')
    box(xs[2], 3, w, 17, F_OUT, G, 'RQ3  Energy and CO$_2$e', [
        'Electricity and heating fuel',
        'beyond the IT load; hourly',
        'marginal CO$_2$e emissions',
        '(Cambium 2024)'], tcol='#2b6b4f')
    for x in xs:
        arrow(x + w / 2, 24.5, x + w / 2, 20.9)
    save(fig, 'fig1_method')


# ---------------------------------------------------------------------------------------------- Fig. 2
def fig_workload(city='denver', week0=105):
    """(a) inference token rate and power over the trace week; (b) IT load under the three rules for one spring
    week; (c) the hosts' aggregate net load that the PV-following rule follows."""
    w = pd.read_csv(workload.WEEK)
    hrs = np.arange(168)
    fig, axs = plt.subplots(3, 1, figsize=(7.2, 6.0), sharex=False)
    ax = axs[0]
    ax.plot(hrs, w.token_rate_norm, color=MUTED, lw=1.0, ls=(0, (3, 1.5)), label='Request (token) rate')
    ax.plot(hrs, w.inference_power_norm, color=INK, lw=1.6, label='Inference power')
    ax.set_xticks(range(0, 169, 24)); ax.set_xticklabels(['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun', ''], ha='left')
    ax.set_xlim(0, 168); ax.set_ylim(0, 2.6); ax.set_ylabel('Relative to\nweekly mean'); ax.legend(loc='upper right', ncol=2)
    ax.set_title('a  Interactive (inference) workload over the trace week, U.S. Central time', loc='left', fontsize=8, color=INK)
    sl = slice(24 * week0, 24 * week0 + 168)
    z = np.load(f'{RES}/hourly_{city}.npz')
    ax = axs[1]
    for nm, col, lab, ls in [('infl', C_NONE, 'No load shifting', '-'), ('vf', C_VF, 'Valley filling', '-'),
                             ('pv', C_PV, 'PV following', '-')]:
        ax.step(hrs, z[f'x_{nm}'][sl], where='post', color=col, lw=1.6, ls=ls, label=lab)
    ax.set_ylim(0, 1.04); ax.set_xlim(0, 168); ax.set_ylabel('IT load\n(fraction of rating)')
    ax.legend(loc='lower right', ncol=3)
    days = pd.date_range('2007-01-01', periods=365, freq='D')[week0:week0 + 7]
    ax.set_xticks(range(0, 169, 24)); ax.set_xticklabels([d.strftime('%a %d %b') for d in days] + [''], ha='left')
    ax.set_title(f'b  IT load under the three operating rules, {short(city)}', loc='left', fontsize=8, color=INK)
    ax = axs[2]
    ax.plot(hrs, z['host_use'][sl], color=MUTED, lw=1.0, ls=(0, (3, 1.5)), label='Electricity use')
    ax.plot(hrs, z['host_net'][sl], color=C_PV, lw=1.6, label='Net load (use minus rooftop PV)')
    ax.axhline(0, color=MUTED, lw=0.8)
    lo = float(z['host_net'][sl].min())
    ax.set_ylim(np.floor(lo) - 0.5, 4.5); ax.legend(loc='upper left', ncol=2)
    ax.set_xlim(0, 168); ax.set_ylabel('Per host\nhome (kW)')
    ax.set_xticks(range(0, 169, 24)); ax.set_xticklabels([d.strftime('%a %d %b') for d in days] + [''], ha='left')
    ax.set_title('c  Signal for PV following: average net load of the host homes without servers', loc='left', fontsize=8, color=INK)
    fig.tight_layout()
    save(fig, 'fig2_workload')


# ---------------------------------------------------------------------------------------------- Fig. 3
def fig_profiles(case='infl'):
    """Average summer and winter day of the load the servers add to the city, per MW of servers."""
    s = S()
    fig, axs = plt.subplots(1, 5, figsize=(7.2, 2.35), sharex=True, sharey=True)
    for ax, key in zip(axs, MAIN):
        z = np.load(f'{RES}/hourly_{key}.npz')
        F = s[(s.city == key) & (s.case == case)].fleet_mw.iloc[0] * 1e3
        for place, col in [('centralized', C_CEN), ('distributed', C_DIS)]:
            inc = z[f'{case}__{place}'] / F
            ax.plot(range(24), day_profile(inc, SUMMER), color=col, lw=1.6)
            ax.plot(range(24), day_profile(inc, WINTER), color=col, lw=1.6, ls=(0, (3, 1.5)))
        ax.axhline(0.7, color=MUTED, lw=0.6, ls=':')
        ax.set_title(NAMES[key], fontsize=8, color=INK)
        ax.set_xticks([0, 6, 12, 18, 24]); ax.set_xlabel('Hour of day')
    axs[0].set_ylabel('Added load per MW\nof servers (MW)')
    axs[-1].text(23.6, 0.705, 'IT load\nalone', fontsize=6, color=MUTED, ha='right', va='bottom')
    h = [plt.Line2D([], [], color=C_CEN, lw=1.6), plt.Line2D([], [], color=C_CEN, lw=1.6, ls=(0, (3, 1.5))),
         plt.Line2D([], [], color=C_DIS, lw=1.6), plt.Line2D([], [], color=C_DIS, lw=1.6, ls=(0, (3, 1.5)))]
    fig.legend(h, ['Data center, summer', 'Data center, winter', 'Host homes, summer', 'Host homes, winter'],
               loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.09))
    fig.tight_layout()
    save(fig, 'fig3_profiles')


# ---------------------------------------------------------------------------------------------- Fig. 4
def fig_peaks():
    """Change in the city's summer peak, winter peak and annual minimum per MW of servers, by placement and rule."""
    s = S(); keys = MAIN; y = np.arange(len(keys))
    cases = [('infl', 'o', 'no load shifting'), ('vf', 'D', 'valley filling'), ('pv', 's', 'PV following')]
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.7), sharey=True)
    n = len(cases) * 2
    for ax, (col, ttl) in zip(axs, [('dpeak_summer_mw', 'Summer peak'), ('dpeak_winter_mw', 'Winter peak'),
                                    ('dmin_mw', 'Annual minimum')]):
        for j, (case, mk, _) in enumerate(cases):
            for k, (place, c) in enumerate([('centralized', C_CEN), ('distributed', C_DIS)]):
                d = s[(s.case == case) & (s.placement == place)].set_index('city').reindex(keys)
                off = (j * 2 + k - (n - 1) / 2) * 0.13
                ax.scatter(d[col] / d.fleet_mw, y + off, s=16, color=c, marker=mk, linewidths=0.6, edgecolors='white', zorder=3)
        if col == 'dpeak_summer_mw':
            d = s[(s.case == 'infl_ac40') & (s.placement == 'distributed')].set_index('city').reindex(keys)
            ax.scatter(d[col] / d.fleet_mw, y - 1.5 * 0.13, s=24, color=C_DIS, marker='x', linewidths=1.3, zorder=4)
        ax.axvline(0, color=MUTED, lw=0.6)
        ax.set_title(ttl, fontsize=8, color=INK); ax.set_xlabel('Change per MW of servers (MW)')
        for yy in y[:-1]:
            ax.axhline(yy + 0.5, color=GRID, lw=0.5)
        ax.grid(axis='y', visible=False)
    axs[0].set_yticks(y); axs[0].set_yticklabels([NAMES[k] for k in keys]); axs[0].invert_yaxis()
    h, l = [], []
    for place, c, pl in [('centralized', C_CEN, 'Data center'), ('distributed', C_DIS, 'Host homes')]:
        for case, mk, rl in cases:
            h.append(plt.Line2D([], [], color=c, marker=mk, ls='', markersize=4.5)); l.append(f'{pl}, {rl}')
        if place == 'centralized':
            h.append(plt.Line2D([], [], color='none', marker='', ls='')); l.append('')
        else:
            h.append(plt.Line2D([], [], color=C_DIS, marker='x', ls='', markersize=5, markeredgewidth=1.3))
            l.append('Host homes, cooling capacity +40%')
    order = [0, 4, 1, 5, 2, 6, 3, 7]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.15),
               columnspacing=1.0, handletextpad=0.2, fontsize=7.5)
    fig.tight_layout()
    save(fig, 'fig4_peaks')


# ---------------------------------------------------------------------------------------------- Fig. 5
def fig_monthly(case='pv'):
    """Per server and month: heating displaced, cooling added, and own PV used by the server."""
    m = pd.read_csv(f'{RES}/monthly.csv'); m = m[m.case == case]
    fig, axs = plt.subplots(1, 5, figsize=(7.2, 2.6), sharex=True, sharey=True)
    x = np.arange(1, 13)
    for ax, key in zip(axs, MAIN):
        d = m[m.city == key].set_index('month').reindex(x)
        ax.bar(x, d.dfuel_kwh, 0.72, color=C_FUEL, label='Heating fuel displaced', edgecolor='white', linewidth=0.5)
        ax.bar(x, d.dheat_e_kwh, 0.72, bottom=d.dfuel_kwh, color=C_HEATE, label='Heating electricity displaced',
               edgecolor='white', linewidth=0.5)
        ax.bar(x, d.dcool_e_kwh, 0.72, color=C_COOL, label='Cooling electricity added', edgecolor='white', linewidth=0.5)
        ax.plot(x, d.pv_used_kwh, color=C_PV, lw=1.4, marker='o', markersize=2.8, label="Server electricity from the host's own PV")
        ax.plot(x, d.it_kwh, color=MUTED, lw=1.0, ls=(0, (3, 1.5)), label='Server electricity use')
        ax.axhline(0, color=MUTED, lw=0.7)
        ax.set_title(NAMES[key], fontsize=8, color=INK)
        ax.set_xticks([1, 4, 7, 10]); ax.set_xticklabels(['Jan', 'Apr', 'Jul', 'Oct'])
    axs[0].set_ylabel('kWh per server per month')
    h, l = axs[0].get_legend_handles_labels()
    order = [2, 3, 4, 0, 1]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc='upper center', ncol=3, bbox_to_anchor=(0.5, 1.16))
    fig.tight_layout()
    save(fig, 'fig7_monthly')


# ---------------------------------------------------------------------------------------------- Fig. 6
def fig_host_day(cities=('denver', 'seattle')):
    """Average spring and summer day of a host's grid exchange: server in the data center, at home without load
    shifting, at home with PV following."""
    fig, axs = plt.subplots(2, len(cities), figsize=(7.2, 4.0), sharex=True, sharey=True)
    for j, key in enumerate(cities):
        z = np.load(f'{RES}/hourly_{key}.npz')
        for i, (mask, sea) in enumerate([(SPRING, 'spring (Mar-May)'), (SUMMER, 'summer (Jun-Aug)')]):
            ax = axs[i, j]
            ax.plot(range(24), day_profile(z['G0_infl'], mask), color=C_CEN, lw=1.6, label='Server in the data center')
            ax.plot(range(24), day_profile(z['G1_infl'], mask), color=C_NONE, lw=1.6, label='Server at home, no load shifting')
            ax.plot(range(24), day_profile(z['G1_pv'], mask), color=C_PV, lw=1.6, ls=(0, (4, 1.5)),
                    label='Server at home, PV following')
            ax.axhline(0, color=MUTED, lw=0.8)
            ax.set_title(f'{short(key)}, {sea}', fontsize=8, color=INK, loc='left')
            ax.set_xticks([0, 6, 12, 18, 24])
            if j == 0:
                ax.set_ylabel('Grid import (+) / export (-)\nper host home (kW)')
            if i == 1:
                ax.set_xlabel('Hour of day')
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc='upper center', ncol=3, bbox_to_anchor=(0.5, 1.04))
    fig.tight_layout()
    save(fig, 'fig5_host_day')


# ---------------------------------------------------------------------------------------------- Fig. 7
def fig_host_bars():
    """Hosts' connection: share of PV exported, share of the server's electricity met by own PV, and the hosts'
    aggregate reverse power flow peak, by placement and operating rule."""
    import key_numbers as kn
    h = pd.read_csv(f'{RES}/hosts.csv'); g = pd.read_csv(f'{RES}/group.csv').set_index(['case', 'city'])
    keys = MAIN; x = np.arange(len(keys)); w = 0.2
    rules = [('infl', 'no load shifting', C_NONE), ('vf', 'valley filling', C_VF), ('pv', 'PV following', C_PV)]
    T = {c: kn.host_table(h, c) for c, _, _ in rules}
    fig, axs = plt.subplots(1, 3, figsize=(7.2, 2.7))
    kw = dict(edgecolor='white', linewidth=0.5)
    axs[0].bar(x - 1.5 * w, T['infl'].exp_share0.reindex(keys) * 100, w, color=C_CEN, label='Server in the data center', **kw)
    axs[2].bar(x - 1.5 * w, g.loc['infl'].reindex(keys).g_rev_pk0_kw, w, color=C_CEN, **kw)
    for k, (c, l, col) in enumerate(rules):
        axs[0].bar(x + (k - 0.5) * w, T[c].exp_share1.reindex(keys) * 100, w, color=col, label=f'Server at home, {l}', **kw)
        axs[1].bar(x + (k - 1) * w * 1.25, T[c].self_suff.reindex(keys) * 100, w * 1.25, color=col, **kw)
        axs[2].bar(x + (k - 0.5) * w, g.loc[c].reindex(keys).g_rev_pk1_kw, w, color=col, **kw)
    axs[0].set_ylabel('% of PV generation'); axs[1].set_ylabel("% of server's added electricity"); axs[2].set_ylabel('kW per host home')
    for ax, t in zip(axs, ['a  PV generation exported', "b  Server supplied by host's own PV", 'c  Peak reverse power flow']):
        ax.set_title(t, loc='left', fontsize=8, color=INK)
        ax.set_xticks(x); ax.set_xticklabels([short(k) for k in keys], rotation=40, ha='right')
        ax.grid(axis='x', visible=False)
    h_, l_ = axs[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.08), columnspacing=1.2)
    fig.tight_layout()
    save(fig, 'fig6_host_connection')


# ---------------------------------------------------------------------------------------------- Fig. 8
def fig_energy_carbon(case='pv'):
    """Energy beyond the IT load and marginal CO2 per MWh of IT: data center, host homes, host homes when the
    surplus could not be exported."""
    s = S(); keys = MAIN; x = np.arange(len(keys))
    fig, axs = plt.subplots(1, 2, figsize=(7.2, 2.9))
    dc = s[(s.case == case) & (s.placement == 'centralized')].set_index('city').reindex(keys)
    dh = s[(s.case == case) & (s.placement == 'distributed')].set_index('city').reindex(keys)
    kw = dict(edgecolor='white', linewidth=0.5)
    w = 0.38
    axs[0].bar(x - w / 2, (dc.elec_inc_gwh - dc.it_gwh) / dc.it_gwh, w, color=C_CEN, label='Data center', **kw)
    axs[0].bar(x + w / 2, (dh.elec_inc_gwh + dh.fuel_inc_gwh - dh.it_gwh) / dh.it_gwh, w, color=C_DIS, label='Host homes', **kw)
    axs[0].set_ylabel('Energy beyond the IT load\nper unit of IT energy')
    axs[0].set_title('a  Electricity and heating fuel', loc='left', fontsize=8, color=INK)
    w = 0.26
    axs[1].bar(x - w, dc.co2_LRMER_MidCase_15_kt / dc.it_gwh, w, color=C_CEN, label='Data center', **kw)
    axs[1].bar(x, dh.co2_LRMER_MidCase_15_kt / dh.it_gwh, w, color=C_DIS, label='Host homes', **kw)
    axs[1].bar(x + w, dh.co2x_LRMER_MidCase_15_kt / dh.it_gwh, w, color='#f6b79b', hatch='////', label='Host homes, export-limited',
               edgecolor=C_DIS, linewidth=0.5)
    for k, d in [(-w, dc), (0, dh)]:
        axs[1].scatter(x + k, d.co2_LRMER_LowRECost_15_kt / d.it_gwh, s=22, color=INK, marker='_', zorder=4, linewidths=1.5,
                       label='Low renewable-cost grid' if k < 0 else None)
    axs[1].scatter(x + w, dh.co2x_LRMER_LowRECost_15_kt / dh.it_gwh, s=22, color=INK, marker='_', zorder=4, linewidths=1.5)
    axs[1].set_ylabel('Marginal CO$_2$e (t per MWh of IT energy)')
    axs[1].set_title('b  Emissions', loc='left', fontsize=8, color=INK)
    for ax in axs:
        ax.set_xticks(x); ax.set_xticklabels([short(k) for k in keys], rotation=40, ha='right')
        ax.axhline(0, color=MUTED, lw=0.7); ax.grid(axis='x', visible=False)
    h, l = axs[1].get_legend_handles_labels()
    order = [1, 2, 3, 0]
    fig.legend([h[i] for i in order], [l[i] for i in order], loc='upper center', ncol=4, bbox_to_anchor=(0.5, 1.07))
    fig.tight_layout()
    save(fig, 'fig8_energy_carbon')


ALL = ['method', 'workload', 'profiles', 'peaks', 'host_day', 'host_bars', 'monthly', 'energy_carbon']
if __name__ == '__main__':
    for f in (sys.argv[1:] or ALL):
        globals()[f'fig_{f}']()
