// ===== Tab: 中证1000 (IM + MO) =====
const TabCsi1000 = {
  template: `
    <div style="display:flex;flex-direction:column;flex:1;overflow-y:auto;padding:8px;gap:8px">
      <!-- IM Tick Data -->
      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">📈 IM 中证1000 期货</span>
          <span class="panel-badge">{{ imTick ? imTick.last_price : '—' }}</span>
          <button class="btn btn-xs btn-primary" @click="subscribeIM" style="margin-left:auto">订阅</button>
        </div>
        <div class="panel-body" style="display:grid;grid-template-columns:repeat(5,1fr);gap:6px;padding:8px" v-if="imTick">
          <div class="stat-card"><div class="stat-label">最新价</div><div class="stat-value">{{ imTick.last_price }}</div></div>
          <div class="stat-card"><div class="stat-label">成交量</div><div class="stat-value">{{ imTick.volume }}</div></div>
          <div class="stat-card"><div class="stat-label">持仓量</div><div class="stat-value">{{ imTick.open_interest }}</div></div>
          <div class="stat-card"><div class="stat-label">最高</div><div class="stat-value">{{ imTick.high_price }}</div></div>
          <div class="stat-card"><div class="stat-label">最低</div><div class="stat-value">{{ imTick.low_price }}</div></div>
        </div>
        <div v-else style="padding:12px;color:var(--text-dim);text-align:center">点击"订阅"获取 IM 行情</div>
      </div>

      <!-- Strategy Signals -->
      <div class="panel">
        <div class="panel-header"><span class="panel-title">🎯 策略信号</span><span class="panel-badge">{{ signal }}</span></div>
        <div class="panel-body" style="display:grid;grid-template-columns:repeat(4,1fr);gap:6px;padding:8px">
          <div class="stat-card" v-for="(v,k) in factors" :key="k">
            <div class="stat-label">{{ k }}</div>
            <div class="stat-value">{{ typeof v === 'number' ? v.toFixed(4) : v }}</div>
          </div>
          <div v-if="!Object.keys(factors).length" style="color:var(--text-dim);grid-column:1/-1;text-align:center;padding:8px">等待行情数据...</div>
        </div>
      </div>

      <!-- MO Options -->
      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">🔢 MO 期权</span>
          <button class="btn btn-xs btn-primary" @click="subscribeMO" style="margin-left:auto">订阅</button>
        </div>
        <div class="panel-body" style="overflow:auto">
          <table class="data-table">
            <thead><tr><th>合约</th><th class="num">最新价</th><th class="num">Delta</th><th class="num">Gamma</th><th class="num">IV</th></tr></thead>
            <tbody>
              <tr v-for="g in greeks" :key="g.symbol">
                <td>{{ g.symbol }}</td>
                <td class="num">{{ g.price }}</td>
                <td class="num">{{ g.delta }}</td>
                <td class="num">{{ g.gamma }}</td>
                <td class="num">{{ (g.iv*100).toFixed(1) }}%</td>
              </tr>
              <tr v-if="!greeks.length"><td colspan="5" class="empty">点击"订阅"获取期权数据</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>`,
  setup() {
    const imTick = ref(null);
    const factors = reactive({});
    const signal = ref('HOLD');
    const greeks = reactive([]);

    async function subscribeIM() {
      try { await $restSubscribe('IM2607', 'CFFEX'); $toast('IM 已订阅', 'success'); }
      catch(e) { $toast('订阅失败', 'error'); }
    }
    async function subscribeMO() {
      // Subscribe to a range of MO strikes
      for (let strike = 5600; strike <= 6400; strike += 200) {
        try { await $restSubscribe(`MO2607-C-${strike}`, 'CFFEX'); } catch(e) {}
        try { await $restSubscribe(`MO2607-P-${strike}`, 'CFFEX'); } catch(e) {}
      }
      $toast('MO 期权链已订阅', 'success');
    }

    // Watch store.tick for IM/MO data
    const _interval = setInterval(() => {
      for (const k of Object.keys(store.tick || {})) {
        const t = store.tick[k];
        if (!t) continue;
        if (k.startsWith('IM')) {
          imTick.value = t;
          // Compute basic factors
          const price = t.last_price || 0;
          const high = t.high_price || price;
          const low = t.low_price || price;
          const vol = t.volume || 0;
          if (price > 0 && !factors.last_price) {
            factors.last_price = price;
            factors.high = high;
            factors.low = low;
            factors.volume = vol;
          }
        }
        if (k.startsWith('MO') && t.last_price > 0) {
          const existing = greeks.find(g => g.symbol === k);
          if (!existing) {
            // Compute quick Greeks
            const S = imTick.value?.last_price || 6000;
            const K = t.option_strike || 0;
            const T = 0.2;
            const sigma = 0.25;
            greeks.push({
              symbol: k,
              price: t.last_price,
              delta: (Math.log(S/K) / (sigma * Math.sqrt(T))).toFixed(3),
              gamma: '—',
              iv: sigma,
            });
          }
        }
      }
    }, 1000);

    onUnmounted(() => clearInterval(_interval));

    return { imTick, factors, signal, greeks, subscribeIM, subscribeMO };
  }
};
