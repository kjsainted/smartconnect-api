from django.db.models import F, Q
from people.models import Person
from .models import AccessPoint, Site, DwellingMembership


def person_for(user):
    return getattr(user, "person", None)


def managed_sites(user):
    return Site.objects.filter(administrator__user=user)


def visible_sites(user):
    return Site.objects.filter(
        Q(administrator__user=user) | Q(operators__person__user=user) |
        Q(dwellings__memberships__person__user=user) | Q(workers__person__user=user)
    ).distinct()


def visible_people(user, write=False):
    sites = managed_sites(user)
    if not write:
        sites = Site.objects.filter(Q(administrator__user=user) | Q(operators__person__user=user))
    registered = Q(registered_by__user=user) if managed_sites(user).exists() else Q(pk__in=[])
    return Person.objects.filter(
        Q(user=user) | registered |
        Q(dwelling_links__dwelling__site__in=sites) | Q(jobs__site__in=sites) |
        Q(managed_sites__in=sites)
    ).distinct()


def invitation_points(user):
    """Puntos que la cuenta puede autorizar, antes de comprobar si están habilitados."""
    person = person_for(user)
    if not person:
        return AccessPoint.objects.none()
    homes = person.dwelling_links.filter(role=DwellingMembership.Role.ADMIN_OWNER)
    common = Q(dwelling__isnull=True, site_id__in=homes.values("dwelling__site_id"))
    private = Q(dwelling__site_id=F("site_id"), dwelling_id__in=homes.values("dwelling_id"))
    authorized = Q(grants__person=person, grants__active=True)
    return AccessPoint.objects.filter(
        Q(site__administrator=person) | (authorized & (common | private))
    ).distinct()


def can_invite(user, access):
    return invitation_points(user).filter(pk=access.pk).exists()
