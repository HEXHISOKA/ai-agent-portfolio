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
        <span class="auth-brand__kicker">新账号 · 新账本</span>
        <h1>开一本自己的<br /><em>店铺经营账。</em></h1>
        <p>
          注册后即可查看每日晨报、异常预警、售后原因、差评主题与利润测算。
          当前为拟真数据演示环境，数据不代表任何真实店铺。
        </p>
      </div>

      <div class="auth-brand__foot">
        <span>FastAPI · Vue 3 · LangGraph</span>
        <span>拟真数据集演示环境</span>
      </div>
    </section>

    <section class="auth-form">
      <div class="auth-card">
        <span class="auth-card__kicker">创建账号</span>
        <h2>注册工作台</h2>
        <p class="auth-card__sub">设置账号与密码，马上进入店铺运营工作台。</p>
        <el-form
          ref="formRef"
          :rules="rules"
          :model="form"
          label-width="0"
          size="large"
          @keyup.enter="register"
        >
          <el-form-item prop="username">
            <label class="field-label" for="register-username">账号</label>
            <el-input id="register-username" v-model="form.username" placeholder="请输入账号" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="password">
            <label class="field-label" for="register-password">密码</label>
            <el-input
              id="register-password"
              type="password"
              v-model="form.password"
              placeholder="6–64 位密码"
              :prefix-icon="Lock"
              show-password
            />
          </el-form-item>
          <el-form-item prop="confirmPassword">
            <label class="field-label" for="register-confirm">确认密码</label>
            <el-input
              id="register-confirm"
              type="password"
              v-model="form.confirmPassword"
              placeholder="请再次输入密码"
              :prefix-icon="Lock"
              show-password
            />
          </el-form-item>
          <el-form-item>
            <el-button type="primary" class="auth-submit" :loading="loadingValue" @click="register">
              注册并进入
            </el-button>
          </el-form-item>
          <div class="auth-foot">
            已有账号？<router-link to="/login">返回登录</router-link>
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
import { registerApi } from '@/api/auth'
import router from '@/router'

const form = reactive({
  username: '',
  password: '',
  confirmPassword: ''
})

const loadingValue = ref(false)
const formRef = ref()

const validatePass = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请确认密码'))
  } else if (value !== form.password) {
    callback(new Error('两次密码输入不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [{ required: true, message: '请输入账号', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, max: 64, message: '密码长度 6-64 位', trigger: 'blur' }
  ],
  confirmPassword: [{ validator: validatePass, trigger: 'blur' }]
}

const register = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loadingValue.value = true
  try {
    const res = await registerApi(form)
    if (res.code === 200) {
      ElMessage.success('注册成功')
      await router.push('/login')
    }
  } finally {
    loadingValue.value = false
  }
}
</script>
