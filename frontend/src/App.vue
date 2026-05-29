<template>
  <div id="app-container">
    <el-container style="height: 100vh">
      <el-header height="50px" class="app-header">
        <div class="header-left">
          <h1>奶茶选址评估系统</h1>
        </div>
        <div class="header-nav">
          <el-menu mode="horizontal" :router="true" :default-active="$route.path">
            <el-menu-item index="/">地图评估</el-menu-item>
            <el-menu-item index="/batch">批量选址</el-menu-item>
          </el-menu>
        </div>
      </el-header>
      <el-main style="padding: 0; overflow: hidden">
        <router-view />
      </el-main>
    </el-container>
  </div>
</template>

<script setup>
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

.app-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  padding: 0 20px;
}

.app-header h1 {
  font-size: 18px;
  color: #303133;
  font-weight: 600;
}

.header-nav .el-menu {
  border-bottom: none;
}
</style>
