// TotalLINK Suite 培训中心多模块总注册表（支持离线 file:// 与静态站点部署）。
// 新增产品模块：新建 data/<产品代码>.js 并调用 academyRegistry.registerProduct(...)，
// 再在 index.html 引入该脚本即可，无需修改已有产品数据。
(function () {
  "use strict";

  const registry = {
    mediaRoot: "file:///Users/liuyongchao/Library/Application%20Support/MediaStudio/PrivateMedia/internal-selects/TotalLINK%20Suite%20操作培训/",
    types: {
      principle: "原理讲解课",
      operation: "功能操作课",
      flow: "业务流程课"
    },
    products: [],
    paths: [
      {
        id: "presales",
        audience: "售前顾问与客户决策层",
        role: "产品推广与快速了解",
        lessons: ["CSP-OVW-001"]
      },
      {
        id: "user",
        audience: "普通用户",
        role: "客户联系人",
        lessons: ["CSP-OVW-001", "CSP-TKT-001", "CSP-TKT-002", "CSP-TKT-004", "CSP-TKT-007"]
      },
      {
        id: "supervisor",
        audience: "业务主管",
        role: "客户管理与问题跟踪",
        lessons: ["CSP-OVW-001", "CSP-TKT-001", "CSP-TKT-002", "CSP-TKT-003", "CSP-TKT-004", "CSP-TKT-005"]
      },
      {
        id: "admin",
        audience: "系统管理员",
        role: "客户管理员、平台管理员",
        lessons: ["CSP-OVW-001", "CSP-TKT-001", "CSP-TKT-005", "CSP-TKT-006"]
      },
      {
        id: "consultant",
        audience: "实施顾问",
        role: "支持顾问",
        lessons: ["CSP-OVW-001", "CSP-TKT-001", "CSP-TKT-002", "CSP-TKT-003", "CSP-TKT-004", "CSP-TKT-007"]
      },
      {
        id: "ops",
        audience: "开发及运维人员",
        role: "平台维护与异常排查",
        lessons: ["CSP-OVW-001", "CSP-TKT-001", "CSP-TKT-006", "CSP-TKT-007"]
      }
    ],
    registerProduct(product) {
      if (!product || !product.id) return;
      const existing = this.products.findIndex(item => item.id === product.id);
      if (existing >= 0) this.products[existing] = product;
      else this.products.push(product);
    }
  };

  window.academyRegistry = registry;
})();
