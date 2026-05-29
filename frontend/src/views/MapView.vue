<template>
  <div class="map-container">
    <div ref="mapContainer" class="map-canvas"></div>

    <!-- 左侧控制面板 -->
    <div class="control-panel">
      <el-card shadow="hover">
        <template #header>
          <span>选址评估</span>
        </template>

        <el-form label-position="top" size="small">
          <el-form-item label="点击地图选点，或输入坐标">
            <div class="coord-inputs">
              <el-input v-model="inputLng" placeholder="经度" />
              <el-input v-model="inputLat" placeholder="纬度" />
            </div>
          </el-form-item>

          <el-form-item label="等时圈设置">
            <div class="isochrone-presets">
              <el-tag
                v-for="preset in presets"
                :key="preset.label"
                :type="activePreset === preset.label ? '' : 'info'"
                effect="plain"
                class="preset-tag"
                @click="selectPreset(preset)"
              >
                {{ preset.label }}
              </el-tag>
            </div>
          </el-form-item>

          <el-form-item label="步行时间(分钟)">
            <el-slider v-model="walkMinutes" :min="5" :max="30" :step="5" show-stops />
          </el-form-item>

          <el-form-item label="驾车时间(分钟)">
            <el-slider v-model="driveMinutes" :min="5" :max="60" :step="5" show-stops />
          </el-form-item>

          <el-button type="primary" :loading="loading" @click="runEvaluation" style="width: 100%">
            计算等时圈 & 评估
          </el-button>
        </el-form>
      </el-card>

      <!-- 评估结果 -->
      <el-card v-if="evaluationResult" shadow="hover" class="result-card">
        <template #header>
          <div class="result-header">
            <span>评估结果</span>
            <el-tag :type="scoreType" size="large">{{ evaluationResult.score }}分</el-tag>
          </div>
        </template>

        <el-descriptions :column="1" size="small" border>
          <el-descriptions-item label="步行覆盖人口">
            {{ evaluationResult.walk_population.toLocaleString() }}
          </el-descriptions-item>
          <el-descriptions-item label="驾车覆盖人口">
            {{ evaluationResult.drive_population.toLocaleString() }}
          </el-descriptions-item>
          <el-descriptions-item label="步行范围竞品">
            {{ evaluationResult.walk_competitors.length }} 家
          </el-descriptions-item>
          <el-descriptions-item label="驾车范围竞品">
            {{ evaluationResult.drive_competitors.length }} 家
          </el-descriptions-item>
        </el-descriptions>

        <div class="score-details" v-if="evaluationResult.score_details">
          <h4>评分明细</h4>
          <div v-for="(val, key) in evaluationResult.score_details" :key="key" class="score-row">
            <span class="score-label">{{ formatScoreKey(key) }}</span>
            <el-progress
              :percentage="Math.abs(val)"
              :color="val >= 0 ? '#67c23a' : '#f56c6c'"
              :stroke-width="8"
            />
          </div>
        </div>
      </el-card>
    </div>

    <!-- 右侧 POI 图层控制 -->
    <div class="layer-panel">
      <el-card shadow="hover" size="small">
        <template #header><span>图层控制</span></template>
        <el-checkbox v-model="showPOI" @change="togglePOILayer">POI聚合层</el-checkbox>
        <el-checkbox v-model="showCompetitors" @change="toggleCompetitorLayer">竞品门店</el-checkbox>
        <el-checkbox v-model="showCandidates" @change="toggleCandidateLayer">候选铺位</el-checkbox>
      </el-card>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import mapboxgl from 'mapbox-gl'
import { useMapStore } from '@/stores/map'
import { calculateIsochrone, evaluateSite, getPOIClusters, getCandidates } from '@/composables/api'

mapboxgl.accessToken = import.meta.env.VITE_MAPBOX_TOKEN

const store = useMapStore()
const mapContainer = ref(null)
let map = null

const inputLng = ref('116.397')
const inputLat = ref('39.908')
const walkMinutes = ref(15)
const driveMinutes = ref(30)
const loading = ref(false)
const evaluationResult = ref(null)
const activePreset = ref('')

const showPOI = ref(true)
const showCompetitors = ref(true)
const showCandidates = ref(true)

const presets = [
  { label: '步行5分钟', profile: 'foot', minutes: 5 },
  { label: '步行15分钟', profile: 'foot', minutes: 15 },
  { label: '驾车15分钟', profile: 'car', minutes: 15 },
  { label: '驾车30分钟', profile: 'car', minutes: 30 },
]

const scoreType = computed(() => {
  if (!evaluationResult.value) return 'info'
  const s = evaluationResult.value.score
  if (s >= 70) return 'success'
  if (s >= 50) return 'warning'
  return 'danger'
})

function formatScoreKey(key) {
  const map = {
    walk_population_score: '步行人口',
    drive_population_score: '驾车人口',
    competitor_penalty: '竞品扣分',
    rent_penalty: '租金扣分',
    frontage_bonus: '门面加分',
    floor_penalty: '楼层扣分',
    final: '综合得分',
  }
  return map[key] || key
}

function selectPreset(preset) {
  activePreset.value = preset.label
  if (preset.profile === 'foot') {
    walkMinutes.value = preset.minutes
  } else {
    driveMinutes.value = preset.minutes
  }
}

onMounted(() => {
  map = new mapboxgl.Map({
    container: mapContainer.value,
    style: 'mapbox://styles/mapbox/light-v11',
    center: [parseFloat(inputLng.value), parseFloat(inputLat.value)],
    zoom: 12,
  })

  map.addControl(new mapboxgl.NavigationControl(), 'top-right')

  map.on('load', () => {
    initMapSources()
    loadPOIClusters()
    loadCandidates()
  })

  map.on('click', (e) => {
    inputLng.value = e.lngLat.lng.toFixed(6)
    inputLat.value = e.lngLat.lat.toFixed(6)

    updateMarker(e.lngLat.lng, e.lngLat.lat)
  })

  map.on('moveend', () => {
    store.setZoom(Math.floor(map.getZoom()))
    if (showPOI.value) loadPOIClusters()
  })
})

onUnmounted(() => {
  if (map) map.remove()
})

let marker = null
function updateMarker(lng, lat) {
  if (marker) marker.remove()
  marker = new mapboxgl.Marker({ color: '#E6A23C' })
    .setLngLat([lng, lat])
    .addTo(map)
}

function initMapSources() {
  map.addSource('walk-isochrone', {
    type: 'geojson',
    data: { type: 'FeatureCollection', features: [] },
  })
  map.addSource('drive-isochrone', {
    type: 'geojson',
    data: { type: 'FeatureCollection', features: [] },
  })
  map.addSource('poi-clusters', {
    type: 'geojson',
    data: { type: 'FeatureCollection', features: [] },
  })
  map.addSource('candidates-src', {
    type: 'geojson',
    data: { type: 'FeatureCollection', features: [] },
  })
  map.addSource('competitors-src', {
    type: 'geojson',
    data: { type: 'FeatureCollection', features: [] },
  })

  // Walk isochrone fill
  map.addLayer({
    id: 'walk-isochrone-fill',
    type: 'fill',
    source: 'walk-isochrone',
    paint: {
      'fill-color': '#409EFF',
      'fill-opacity': 0.2,
    },
  })
  map.addLayer({
    id: 'walk-isochrone-line',
    type: 'line',
    source: 'walk-isochrone',
    paint: {
      'line-color': '#409EFF',
      'line-width': 2,
    },
  })

  // Drive isochrone fill
  map.addLayer({
    id: 'drive-isochrone-fill',
    type: 'fill',
    source: 'drive-isochrone',
    paint: {
      'fill-color': '#67C23A',
      'fill-opacity': 0.1,
    },
  })
  map.addLayer({
    id: 'drive-isochrone-line',
    type: 'line',
    source: 'drive-isochrone',
    paint: {
      'line-color': '#67C23A',
      'line-width': 2,
      'line-dasharray': [2, 2],
    },
  })

  // POI cluster circles
  map.addLayer({
    id: 'poi-cluster-circles',
    type: 'circle',
    source: 'poi-clusters',
    filter: ['==', ['get', 'cluster'], true],
    paint: {
      'circle-color': '#F56C6C',
      'circle-radius': [
        'interpolate', ['linear'], ['get', 'point_count'],
        1, 8,
        10, 15,
        100, 25,
        1000, 40,
      ],
      'circle-opacity': 0.7,
      'circle-stroke-width': 1,
      'circle-stroke-color': '#fff',
    },
  })
  map.addLayer({
    id: 'poi-cluster-count',
    type: 'symbol',
    source: 'poi-clusters',
    filter: ['==', ['get', 'cluster'], true],
    layout: {
      'text-field': ['get', 'point_count'],
      'text-size': 12,
    },
    paint: {
      'text-color': '#fff',
    },
  })

  // Individual POI points (zoom >= 16)
  map.addLayer({
    id: 'poi-points',
    type: 'circle',
    source: 'poi-clusters',
    filter: ['==', ['get', 'cluster'], false],
    paint: {
      'circle-color': '#E6A23C',
      'circle-radius': 5,
      'circle-stroke-width': 1,
      'circle-stroke-color': '#fff',
    },
  })

  // Candidates
  map.addLayer({
    id: 'candidates-layer',
    type: 'circle',
    source: 'candidates-src',
    paint: {
      'circle-color': '#9B59B6',
      'circle-radius': 8,
      'circle-stroke-width': 2,
      'circle-stroke-color': '#fff',
    },
  })

  // Competitors - circle marker (no sprite icon dependency)
  map.addLayer({
    id: 'competitors-layer',
    type: 'circle',
    source: 'competitors-src',
    paint: {
      'circle-color': '#F56C6C',
      'circle-radius': 7,
      'circle-stroke-width': 2,
      'circle-stroke-color': '#fff',
    },
  })
  map.addLayer({
    id: 'competitors-label',
    type: 'symbol',
    source: 'competitors-src',
    layout: {
      'text-field': ['get', 'brand'],
      'text-size': 10,
      'text-offset': [0, 1.5],
      'text-anchor': 'top',
    },
    paint: {
      'text-color': '#F56C6C',
      'text-halo-color': '#fff',
      'text-halo-width': 1,
    },
  })
}

async function loadPOIClusters() {
  if (!map || !showPOI.value) return
  const bounds = map.getBounds()
  const bbox = [
    bounds.getWest(),
    bounds.getSouth(),
    bounds.getEast(),
    bounds.getNorth(),
  ]
  const zoom = Math.floor(map.getZoom())

  try {
    const data = await getPOIClusters(bbox, zoom)
    map.getSource('poi-clusters')?.setData(data)
  } catch (e) {
    console.error('加载POI聚合失败', e)
  }
}

async function loadCandidates() {
  try {
    const data = await getCandidates()
    store.setCandidates(data)
    const features = data.map(c => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [c.lng, c.lat] },
      properties: { id: c.id, name: c.name, score: c.score },
    }))
    map.getSource('candidates-src')?.setData({
      type: 'FeatureCollection',
      features,
    })
  } catch (e) {
    console.error('加载候选铺位失败', e)
  }
}

async function runEvaluation() {
  const lng = parseFloat(inputLng.value)
  const lat = parseFloat(inputLat.value)
  if (isNaN(lng) || isNaN(lat)) return

  loading.value = true
  updateMarker(lng, lat)

  try {
    const result = await evaluateSite({
      location: { lng, lat },
      walk_minutes: walkMinutes.value,
      drive_minutes: driveMinutes.value,
    })

    evaluationResult.value = result
    store.setEvaluation(result)

    // Draw isochrones on map
    map.getSource('walk-isochrone')?.setData({
      type: 'FeatureCollection',
      features: [{ type: 'Feature', geometry: result.walk_isochrone, properties: {} }],
    })
    map.getSource('drive-isochrone')?.setData({
      type: 'FeatureCollection',
      features: [{ type: 'Feature', geometry: result.drive_isochrone, properties: {} }],
    })

    // Show competitors
    const compFeatures = result.walk_competitors.map(c => ({
      type: 'Feature',
      geometry: { type: 'Point', coordinates: [c.lng, c.lat] },
      properties: { brand: c.brand, name: c.name },
    }))
    map.getSource('competitors-src')?.setData({
      type: 'FeatureCollection',
      features: compFeatures,
    })

    map.flyTo({ center: [lng, lat], zoom: 14 })
  } catch (e) {
    console.error('评估失败', e)
  } finally {
    loading.value = false
  }
}

function togglePOILayer(val) {
  if (!map) return
  const visibility = val ? 'visible' : 'none'
  map.setLayoutProperty('poi-cluster-circles', 'visibility', visibility)
  map.setLayoutProperty('poi-cluster-count', 'visibility', visibility)
  map.setLayoutProperty('poi-points', 'visibility', visibility)
  if (val) loadPOIClusters()
}

function toggleCompetitorLayer(val) {
  if (!map) return
  const visibility = val ? 'visible' : 'none'
  map.setLayoutProperty('competitors-layer', 'visibility', visibility)
  map.setLayoutProperty('competitors-label', 'visibility', visibility)
}

function toggleCandidateLayer(val) {
  if (!map) return
  map.setLayoutProperty('candidates-layer', 'visibility', val ? 'visible' : 'none')
}
</script>

<style scoped>
.map-container {
  position: relative;
  width: 100%;
  height: 100%;
}

.map-canvas {
  width: 100%;
  height: 100%;
}

.control-panel {
  position: absolute;
  top: 10px;
  left: 10px;
  width: 320px;
  max-height: calc(100vh - 80px);
  overflow-y: auto;
  z-index: 10;
}

.control-panel .el-card + .el-card {
  margin-top: 10px;
}

.layer-panel {
  position: absolute;
  top: 10px;
  right: 50px;
  z-index: 10;
}

.isochrone-presets {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.preset-tag {
  cursor: pointer;
}

.coord-inputs {
  display: flex;
  gap: 8px;
  width: 100%;
}

.coord-inputs .el-input {
  flex: 1;
}

.result-card .result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.score-details {
  margin-top: 12px;
}

.score-details h4 {
  font-size: 13px;
  margin-bottom: 8px;
  color: #606266;
}

.score-row {
  display: flex;
  align-items: center;
  margin-bottom: 6px;
}

.score-label {
  font-size: 12px;
  width: 70px;
  flex-shrink: 0;
  color: #909399;
}
</style>
