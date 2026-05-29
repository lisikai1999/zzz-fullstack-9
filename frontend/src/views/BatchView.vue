<template>
  <div class="batch-container">
    <el-row :gutter="20" style="height: 100%">
      <!-- 左侧配置 -->
      <el-col :span="8" style="height: 100%; overflow-y: auto; padding: 20px">
        <el-card>
          <template #header>
            <span>P-中位数批量选址</span>
          </template>

          <el-alert
            type="info"
            :closable="false"
            show-icon
            style="margin-bottom: 16px"
          >
            从候选铺位中，选出最优的 K 个门店位置，使所有需求点到最近门店的加权距离最小化。
          </el-alert>

          <el-form label-position="top" size="default">
            <el-form-item label="选择候选铺位">
              <el-select
                v-model="selectedCandidateIds"
                multiple
                filterable
                placeholder="选择参与计算的候选点"
                style="width: 100%"
              >
                <el-option
                  v-for="c in candidates"
                  :key="c.id"
                  :label="`${c.name || c.address || '点' + c.id} (${c.district || ''})`"
                  :value="c.id"
                />
              </el-select>
            </el-form-item>

            <el-form-item label="选出门店数量 K">
              <el-input-number
                v-model="k"
                :min="1"
                :max="Math.max(selectedCandidateIds.length - 1, 1)"
                :step="1"
              />
            </el-form-item>

            <el-form-item label="最大服务半径(km)">
              <el-slider v-model="maxDistance" :min="1" :max="20" :step="0.5" show-input />
            </el-form-item>

            <el-button
              type="primary"
              :loading="loading"
              :disabled="selectedCandidateIds.length < 2"
              @click="runBatchSelection"
              style="width: 100%"
            >
              开始计算最优选址
            </el-button>
          </el-form>
        </el-card>

        <!-- 结果 -->
        <el-card v-if="result" style="margin-top: 16px">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center">
              <span>选址结果</span>
              <el-tag type="success">覆盖率 {{ result.total_demand_covered }}%</el-tag>
            </div>
          </template>

          <el-descriptions :column="1" size="small" border>
            <el-descriptions-item label="目标函数值">
              {{ result.objective_value }}
            </el-descriptions-item>
            <el-descriptions-item label="迭代次数">
              {{ result.iterations }}
            </el-descriptions-item>
          </el-descriptions>

          <el-divider />

          <h4 style="margin-bottom: 10px">选中的 {{ result.selected_sites.length }} 个点</h4>
          <el-table :data="result.selected_sites" size="small" stripe>
            <el-table-column prop="name" label="名称" />
            <el-table-column prop="district" label="区域" width="80" />
            <el-table-column prop="rent_monthly" label="月租(元)" width="100">
              <template #default="{ row }">
                {{ row.rent_monthly ? row.rent_monthly.toLocaleString() : '-' }}
              </template>
            </el-table-column>
            <el-table-column prop="area_sqm" label="面积m²" width="80" />
          </el-table>
        </el-card>
      </el-col>

      <!-- 右侧地图 -->
      <el-col :span="16" style="height: 100%">
        <div ref="batchMapContainer" class="batch-map"></div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import mapboxgl from 'mapbox-gl'
import { getCandidates, batchSelect } from '@/composables/api'

mapboxgl.accessToken = import.meta.env.VITE_MAPBOX_TOKEN

const batchMapContainer = ref(null)
let map = null

const candidates = ref([])
const selectedCandidateIds = ref([])
const k = ref(3)
const maxDistance = ref(5)
const loading = ref(false)
const result = ref(null)

onMounted(async () => {
  map = new mapboxgl.Map({
    container: batchMapContainer.value,
    style: 'mapbox://styles/mapbox/light-v11',
    center: [116.397, 39.908],
    zoom: 11,
  })

  map.addControl(new mapboxgl.NavigationControl())

  map.on('load', () => {
    map.addSource('all-candidates', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features: [] },
    })
    map.addSource('selected-sites', {
      type: 'geojson',
      data: { type: 'FeatureCollection', features: [] },
    })

    map.addLayer({
      id: 'all-candidates-layer',
      type: 'circle',
      source: 'all-candidates',
      paint: {
        'circle-color': '#909399',
        'circle-radius': 6,
        'circle-stroke-width': 1,
        'circle-stroke-color': '#fff',
      },
    })

    map.addLayer({
      id: 'selected-sites-layer',
      type: 'circle',
      source: 'selected-sites',
      paint: {
        'circle-color': '#67C23A',
        'circle-radius': 12,
        'circle-stroke-width': 3,
        'circle-stroke-color': '#fff',
      },
    })

    map.addLayer({
      id: 'selected-sites-label',
      type: 'symbol',
      source: 'selected-sites',
      layout: {
        'text-field': ['get', 'name'],
        'text-size': 12,
        'text-offset': [0, 2],
      },
      paint: {
        'text-color': '#303133',
        'text-halo-color': '#fff',
        'text-halo-width': 1,
      },
    })

    loadCandidateData()
  })
})

onUnmounted(() => {
  if (map) map.remove()
})

async function loadCandidateData() {
  try {
    const data = await getCandidates()
    candidates.value = data

    const features = data.map(c => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [c.lng, c.lat] },
      properties: { id: c.id, name: c.name || `点${c.id}` },
    }))
    map.getSource('all-candidates')?.setData({
      type: 'FeatureCollection',
      features,
    })

    if (data.length > 0) {
      const bounds = new mapboxgl.LngLatBounds()
      data.forEach(c => bounds.extend([c.lng, c.lat]))
      map.fitBounds(bounds, { padding: 50 })
    }
  } catch (e) {
    console.error('加载候选点失败', e)
  }
}

async function runBatchSelection() {
  if (selectedCandidateIds.value.length < 2) return
  loading.value = true

  try {
    const res = await batchSelect({
      candidate_ids: selectedCandidateIds.value,
      k: k.value,
      demand_weight_field: 'population',
      max_distance_km: maxDistance.value,
    })
    result.value = res

    const features = res.selected_sites.map(s => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [s.lng, s.lat] },
      properties: { id: s.id, name: s.name || `点${s.id}` },
    }))
    map.getSource('selected-sites')?.setData({
      type: 'FeatureCollection',
      features,
    })

    if (features.length > 0) {
      const bounds = new mapboxgl.LngLatBounds()
      features.forEach(f => bounds.extend(f.geometry.coordinates))
      map.fitBounds(bounds, { padding: 80 })
    }
  } catch (e) {
    console.error('批量选址失败', e)
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.batch-container {
  height: 100%;
  width: 100%;
}

.batch-map {
  width: 100%;
  height: 100%;
  min-height: 500px;
}
</style>
