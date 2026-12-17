<template>
  <div class="auth-page">
    <section class="auth-brand">
      <div class="auth-brand__top">
        <div class="auth-brand__seal">
          <el-icon :size="25"><DataAnalysis /></el-icon>
        </div>
        <div class="auth-brand__word">
          <strong>电商分析 Agent</strong>
          <small>跨境店铺运营台</small>
        </div>
      </div>

      <div class="auth-brand__main">
        <span class="auth-brand__kicker">本店经营 · 每日复盘</span>
        <h1>把每天的生意，<br />算清楚，<em>看明白。</em></h1>
        <p>
          晨报、异常预警、售后退款、差评语义、真实利润与履约库存，收在同一张运营账本里。
          问一句就能下钻，从数据一路看到下一步动作。
        </p>
      </div>

      <div class="auth-brand__foot">
        <span>FastAPI · Vue 3 · LangGraph</span>
        <span>拟真数据集演示环境</span>
      </div>
    </section>

    <section class="auth-form">
      <div class="auth-card">
        <span class="auth-card__kicker">欢迎回来</span>
        <h2>登录工作台</h2>
        <p class="auth-card__sub">输入店铺运营账号，继续查看今天的经营情况。</p>
        <el-form
          ref="formRef"
          :model="form"
          :rules="rules"
          label-width="0"
          size="large"
          @keyup.enter="login"
        >
          <el-form-item prop="username">
            <label class="field-label" for="login-username">账号</label>
            <el-input id="login-username" v-model="form.username" placeholder="用户名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="password">
            <label class="field-label" for="login-password">密码</label>
            <el-input
              id="login-password"
              v-model="form.password"
              type="password"
              placeholder="密码"
              :prefix-icon="Lock"
              show-password
            />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" class="auth-submit" :loading="loadingValue" @click="login">
              登录
            </el-button>
          </el-form-item>
          <div class="auth-foot">
            还没有账号？<router-link to="/register">立即注册</router-link>
          </div>
        </el-form>
      </div>
    </section>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { User, Lock, DataAnalysis } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import router from '@/router'
import { loginApi } from '@/api/auth'
import { useUser } from '@/utils/user'

const { saveLoginData } = useUser()

const formRef = ref()
const form = reactive({
  username: '',
  password: ''
})
const loadingValue = ref(false)

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const login = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loadingValue.value = true
  try {
    const res = await loginApi(form)
    if (res.code === 200) {
      saveLoginData(res.data)
      ElMessage.success('登录成功')
      await router.push('/manager/home')
    }
  } finally {
    loadingValue.value = false
  }
}
</script>
