from enum import StrEnum


class RoleCode(StrEnum):
  DEVELOPER = "developer"
  PUBLISHER = "publisher"


class PermissionCode(StrEnum):
  EDIT_METADATA = "edit_metadata"
  MANAGE_IMAGES = "manage_images"
  EDIT_REQUIREMENTS = "edit_requirements"
  UPLOAD_BUILDS = "upload_builds"
  MANAGE_VERSIONS = "manage_versions"
  MANAGE_PRICES = "manage_prices"
  MANAGE_DISCOUNTS = "manage_discounts"
  VIEW_SALES = "view_sales"
  SUBMIT_REVIEW = "submit_review"
  MANAGE_MEMBERS = "manage_members"
