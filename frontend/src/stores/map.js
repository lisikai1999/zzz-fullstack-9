import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const useMapStore = defineStore('map', () => {
  const selectedCandidate = ref(null)
  const isochrones = ref([])
  const evaluationResult = ref(null)
  const candidates = ref([])
  const poiClusters = ref(null)
  const currentZoom = ref(10)
  const loading = ref(false)

  function setCandidate(candidate) {
    selectedCandidate.value = candidate
  }

  function addIsochrone(isochrone) {
    isochrones.value.push(isochrone)
  }

  function clearIsochrones() {
    isochrones.value = []
  }

  function setEvaluation(result) {
    evaluationResult.value = result
  }

  function setCandidates(list) {
    candidates.value = list
  }

  function setPOIClusters(data) {
    poiClusters.value = data
  }

  function setZoom(zoom) {
    currentZoom.value = zoom
  }

  function setLoading(val) {
    loading.value = val
  }

  return {
    selectedCandidate,
    isochrones,
    evaluationResult,
    candidates,
    poiClusters,
    currentZoom,
    loading,
    setCandidate,
    addIsochrone,
    clearIsochrones,
    setEvaluation,
    setCandidates,
    setPOIClusters,
    setZoom,
    setLoading,
  }
})
