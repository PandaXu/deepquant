// ===== Tab: 中证1000 =====
const TabCsi1000 = {
  template: `
    <div style="display:flex;flex-direction:column;flex:1;overflow-y:auto;padding:8px;gap:8px">
      <!-- IM Strategy Status -->
      <div class="panel">
        <div class="panel-header"><span class="panel-title">📈 IM 期货趋势策略</span></div>
        <div class="panel-body" style="padding:12px;display:grid;grid-template-columns:repeat(4,1fr);gap:8px">
          <div class="stat-card">
            <div class="stat-label">持仓</div>
            <div class="stat-value" :class="strategy.position > 0 ? 'up' : (strategy.position < 0 ? 'down' : '')">{{ strategy.position || 0 }} 手</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">入场价</div>
            <div class="stat-value">{{ strategy.entryPrice || '—' }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">最新信号</div>
            <div class="stat-value" :class="signalCls">{{ strategy.lastSignal || 'HOLD' }}</div>
          </div>
          <div class="stat-card">
            <div class="stat-label">PnL</div>
            <div class="stat-value" :class="pnlCls">{{ strategy.pnl || '—' }}</div>
          </div>
        </div>
      </div>

      <!-- Factors -->
      <div class="panel">
        <div class="panel-header"><span class="panel-title">📊 技术因子</span></div>
        <div class="panel-body" style="padding:8px;display:grid;grid-template-columns:repeat(4,1fr);gap:4px">
          <div v-for="(v,k) in factors" :key="k" class="factor-row">
            <span class="factor-label">{{ k }}</span>
            <span class="factor-value">{{ typeof v === 'number' ? v.toFixed(4) : v }}</span>
          </div>
          <div v-if="!Object.keys(factors).length" style="color:var(--text-dim);grid-column:1/-1;text-align:center;padding:12px">等待数据...</div>
        </div>
      </div>

      <!-- Option Greeks -->
      <div class="panel">
        <div class="panel-header"><span class="panel-title">🔢 MO 期权希腊字母</span></div>
        <div class="panel-body" style="overflow:auto">
          <table class="data-table">
            <thead><tr><th>合约</th><th class="num">Delta</th><th class="num">Gamma</th><th class="num">Theta</th><th class="num">Vega</th><th class="num">Rho</th><th class="num">IV</th></tr></thead>
            <tbody>
              <tr v-for="g in greeks" :key="g.symbol">
                <td>{{ g.symbol }}</td>
                <td class="num">{{ g.delta }}</td><td class="num">{{ g.gamma }}</td>
                <td class="num">{{ g.theta }}</td><td class="num">{{ g.vega }}</td>
                <td class="num">{{ g.rho }}</td><td class="num">{{ (g.iv*100).toFixed(1) }}%</td>
              </tr>
              <tr v-if="!greeks.length"><td colspan="7" class="empty">等待期权数据...</td></tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Vol Surface -->
      <div class="panel">
        <div class="panel-header"><span class="panel-title">🌡️ 波动率曲面</span></div>
        <div ref="surfaceEl" style="height:300px"></div>
      </div>
    </div>`,
  setup() {
    const factors = reactive({});
    const strategy = reactive({ position: 0, entryPrice: 0, lastSignal: 'HOLD', pnl: 0 });
    const greeks = reactive([]);
    const surfaceEl = ref(null);
    let surfaceChart = null;

    const signalCls = computed(() => ({
      up: strategy.lastSignal === 'BUY',
      down: strategy.lastSignal === 'SELL',
    }));
    const pnlCls = computed(() => ({
      up: parseFloat(strategy.pnl) > 0,
      down: parseFloat(strategy.pnl) < 0,
    }));

    onMounted(() => {
      // Listen for factor/signal/greeks events from WS
      if (window.addEventListener) {
        // Events arrive via store.js WS and are emitted as custom events
      }
      if (surfaceEl.value) {
        surfaceChart = echarts.init(surfaceEl.value, 'dark');
        surfaceChart.setOption({
          tooltip: {},
          grid: { left: '10%', right: '5%', bottom: '10%', top: '5%' },
          xAxis: { type: 'category', name: '行权价' },
          yAxis: { type: 'category', name: '到期日' },
          visualMap: { min: 0, max: 0.5, calculable: true, orient: 'vertical', left: 'left' },
          series: [{ type: 'heatmap', data: [] }],
        });
      }
    });

    return { factors, strategy, greeks, surfaceEl, signalCls, pnlCls };
  }
};
