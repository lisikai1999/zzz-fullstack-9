import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'map',
    component: () => import('./views/MapView.vue'),
  },
  {
    path: '/batch',
    name: 'batch',
    component: () => import('./views/BatchView.vue'),
  },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
